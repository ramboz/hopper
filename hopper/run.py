"""The way of a slice, and what is going on."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from time import sleep
from urllib.parse import quote

from hopper import beside, copilot, walls, worker
from hopper.description import beginning, harmless, hidden, readable
from hopper.log import DayIsFull, Log, Lost, NotStarted, Refused, Stop, is_amount, locked
from hopper.project import (CHECK, CHECKS, CLAIMS, FAILED, RUNNING, SILENT, GitHub, Project, check_limit, gh_command, last_line, run,
                            tries)

# Never pushed, whatever servo.json says. A name also stands for all below it, and many disks don't care about letter case.
TOOL_SETTINGS = re.compile(r"((.*/)?(\.claude|\.mcp\.json)|\.github|servo\.json|hopper\.json)(/.*)?", re.I | re.S)
OVER = {"ready": "waiting for the owner", "stopped": "stopped at a decision", "stuck": "stuck", "merged": "merged", "closed": "closed"}
STEPS = {"claim": "attempt", "start": "clear", "failed": "attempt", "taken": "publish", "pr": "check", "checked": "review", "reviewed": "finish"}
TROUBLE = {"dirty": "it conflicts with main", "behind": "it is behind main"}
PREFIX = re.compile(r"(feat|fix|perf|docs|chore|refactor|test|build|ci|style|revert)(\([^)]*\))?!?\s*:(?!:)\s*(?=\S)", re.I)
LONGEST_TITLE = 256  # GitHub refuses a longer one
FOREIGN = "somebody else has pushed to its branch"
AGAIN = "start it again on GitHub, then `hopper run`"
NO_VERDICT = ("cancelled", "timed_out", "startup_failure", "stale")  # GitHub ended the job, not servo
PAUSE, POLLS = 15, 240  # seconds between two questions to GitHub, and how often: an hour
OLDEST = (2, 1, 326)  # of Claude Code: older ones had holes in the walls


# What each worker is asked for at the end. This wording was tried.
DESCRIPTION = """Your last message becomes the text of the pull request, word for word. Write it once all is committed, for an owner who has \
opened neither the slice nor the diff: in plain words, in Markdown, at most 400 words, and only what you have seen yourself. Begin with the first \
heading, with nothing before it:
## What changes
What is different for somebody who uses the project, before and after. Show it with a command and its output, or another example, if there is one.
## How
The approach in a few lines, and the places in the code that matter most.
## What to look at
Choices you made where the slice was silent, what you wrote in its `## Notes`, risks, and what is left open. If there is nothing, say so.
## Tests
What you ran and what it showed, and what you didn't try.
If you stopped at a decision, say under the first heading which one you propose, why the slice can't be built without it, and what the owner \
can choose from.
"""


class Failed(Exception):
    """The try has failed. The reasons are for the next worker, one on each line."""


def clean(text):
    """Without what a terminal would take for an order, or what hides or turns text round."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", text)


def say(text):
    print(clean(f"{datetime.now():%H:%M:%S} {text}".replace("\n", "; ")), flush=True)


def cut(text):
    """Reasons go into a prompt and a comment."""
    return text[:6000] + "\n(and more)" * (len(text) > 6000)


def words(error):
    return str(error) if isinstance(error, Stop) else "hopper was stopped" if isinstance(error, SystemExit) else repr(error)


def servo(*args):
    """What $HOPPER_SERVO names, or else `servo` in the PATH, or else the one of the plugin."""
    try:
        name, *more = shlex.split(os.environ.get("HOPPER_SERVO", "")) or ["servo" if shutil.which("servo") else worker.find_servo()]
    except ValueError as e:
        raise Stop(f"$HOPPER_SERVO can't be read: {e}") from None
    if not name:
        raise Stop("the command servo is not found, so install the plugin servo, version 1 or later, put `servo` in your PATH, or name it in $HOPPER_SERVO")
    return [os.path.abspath(name) if "/" in name else name, *more, *args]  # it is started from another folder


def public(text):
    """Reasons as others may see them: `hidden`, and no way out of the code block."""
    return hidden(text).replace("`", "'")


def judge(project, head, *more):
    """Ask `servo check --static`. Returns the claimed slices, whether the worker stopped, and what is wrong: only a clear answer counts."""
    done = run(*servo("check", "--static", "--json", "--base", project.main, "--head", head, *more), cwd=project.repo)
    why = last_line(done.stderr)
    with suppress(ValueError, KeyError, TypeError, AttributeError):
        answer = json.loads(done.stdout)
        wrong = [x.strip() for x in answer["reasons"]]
        if (done.returncode, answer["verdict"], answer["static"], bool(wrong)) in ((3, "pass", True, False), (1, "fail", True, True)):
            return answer["claims"]["slices"], answer["stopped"], wrong
        why = "; ".join(wrong) or why
    raise Stop(f"`servo check` gave no clear answer (exit {done.returncode}): {why}")


def check_claude():
    """Claude Code is there, and new enough for the walls. What isn't known is no pass."""
    claude = shutil.which("claude")
    if not claude:
        raise Stop("the command claude is not found, so put Claude Code in your PATH")
    found = None
    with suppress(OSError, subprocess.TimeoutExpired):
        done = subprocess.run([claude, "--version"], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        found = not done.returncode and re.match(r"([0-9]+)\.([0-9]+)\.([0-9]+)", done.stdout)
    if not found:
        raise Stop(f"the version of Claude Code can't be read from `{claude} --version`")
    if tuple(map(int, found.groups())) < OLDEST:
        raise Stop(f"Claude Code {found[0]} at {claude} is too old: hopper needs {'.'.join(map(str, OLDEST))} or later")


class Hopper:
    """Each step ends with a line in the log, and `drive` finds the next step there. So a run goes on where a killed one was."""

    def __init__(self):
        self.project = Project()
        self.log = Log(self.project.home)
        self.updated = set()  # the slices that this run has brought up to date
        origin = self.project.git("remote", "get-url", "origin", check=False)
        if origin.returncode:  # 2: there is none. git translates its words, so they don't tell
            raise Stop("this project has no remote `origin`. hopper needs a project on GitHub: push it there first, with `origin` as the remote's name"
                       if origin.returncode == 2 else f"git remote: {last_line(origin.stderr)}")
        self.github = GitHub(origin.stdout)

    def prepare(self):
        """All of this is free, and shows that the settings, servo and the login are right before anything is spent."""
        project = self.project
        check_limit(project.settings, project.review_cap, project.rounds, project.branch)
        self.plugin = worker.find_plugin()
        if wrong := judge(project, project.main)[2]:
            raise Stop(f"servo check doesn't work on {project.branch}: {'; '.join(wrong)}")
        repository = self.github.api("GET")
        self.url = repository.get("html_url")  # not from the remote's address, which may be an ssh alias
        if not (repository.get("permissions") or {}).get("push"):
            raise Stop("the login of `gh` may not push to this repository")
        if project.review_cap and (me := json.loads(self.github.gh("api", "user"))["login"]).lower() not in project.owners:
            raise Stop(f"{me} is not one of the `owners` in servo.json on {project.branch}, so `servo review` would refuse to work")

    def mine(self, slice_id, events=None):
        """The state of a claim that this computer made, or None. If the branch is elsewhere, somebody else has been at it."""
        state = self.log.state(slice_id, events)
        return state if state and self.project.claims.get(slice_id) in state.heads else None

    def run(self, everything):
        project, seen, ended = self.project, set(), ""
        try:
            project.read()
            if gone := self.missing():  # first: nothing on GitHub changes
                raise Stop(gone[0])
            self.sweep()
            self.prepare()
            self.refresh()
            while piece := next((s for s in self.left() + project.choose()[0] if s.id not in seen), None):
                seen.add(piece.id)
                with locked(project.home / f"{piece.id}.lock", wait=False) as free:
                    project.read()  # another hopper here may just have let go of it
                    over = free and (piece in self.left() or self.claim(piece)) and self.drive(piece)
                project.read()
                if over and not everything:
                    break
        except (Exception, SystemExit) as e:
            ended = words(e)
            self.log.add("ended", None, reason=ended)
            raise
        finally:
            free = project.choose()[0] if ended else []
            for row in self.rows():
                if row["state"] == "not started" and row["slice"] in {s.id for s in free}:
                    continue  # said below, once
                if row["slice"] in seen or row["state"] != "merged":
                    say(line({**row, "reason": row["reason"] or ended * (row["state"] == "not finished")}))
            for piece in free:
                say(f"{piece.id}: not started. {ended}")
            if not ended:
                say("that is all" if seen else "nothing to start")

    def sweep(self):
        """The branch of a merged slice goes, if it is still where hopper left it."""
        for slice_id in sorted(self.project.done & self.project.claims.keys()):
            try:
                with locked(self.project.home / f"{slice_id}.lock", wait=False) as free:
                    state, tip = free and self.mine(slice_id), self.project.claims[slice_id]
                    pulls = state and ([state.pull] if state.pull else self.github.closed(f"hopper/{slice_id}", tip))  # killed too early
                    if any(self.github.pull(x)[0] == "merged" for x in pulls or ()):
                        if state.step != "merged":  # first: without the branch, only this line says it
                            self.log.add("merged", slice_id, state.tries)
                        flag, said = self.project.push("", slice_id, f"--force-with-lease={CLAIMS}{slice_id}:{tip}")  # nobody's push is lost
                        say(f"{slice_id}: merged, and its branch hopper/{slice_id} " + (f"stays: {said}" if flag == "!" else "is deleted"))
            except Exception as e:  # the run goes on, and the next one tries again
                say(f"{slice_id}: the branch hopper/{slice_id} stays for now: {e}")

    def refresh(self):
        """Merge main into the first pull request that waits for the owner and is behind. `drive` pushes it, and has it checked and reviewed.
        One in a run is enough: each merge puts the others behind again, and each review costs money."""
        held = self.held()
        for n in range(5):  # GitHub may need a moment to know
            sleep(PAUSE * bool(n))
            seen = self.asked({x: state for x, state in held.items() if state.step == "ready"})
            if (None, "unknown") not in seen.values():
                break
        for slice_id in self.due(held, seen):
            with locked(self.project.home / f"{slice_id}.lock", wait=False) as free:
                state = free and self.mine(slice_id)
                try:
                    if state and state.step == "ready":
                        self.update(slice_id, state)
                    break
                except Stop as e:  # a conflict, say: then the next one
                    self.log.add("waits", slice_id, reason=str(e))
                    say(f"{slice_id}: {e}")

    def asked(self, states):
        """What GitHub says of their pull requests. If it gives no answer, that one is left out."""
        found = {}
        for slice_id, state in states.items():
            if state and state.pull and slice_id in self.project.claims:
                with suppress(Stop):
                    found[slice_id] = self.github.pull(state.pull)
        return found

    def due(self, held, seen):
        """The slices whose pull requests wait for the owner and are behind main. None of them, if one can be merged or is being brought up to date."""
        behind = []
        for slice_id, state in held.items():
            how, trouble = seen.get(slice_id, (None, None))
            if state.step == "ready" and not how:
                if trouble not in TROUBLE:
                    return []
                behind += [slice_id] * (trouble == "behind" and not state.reason)  # with a reason, it has passed without a review
            elif state.step not in OVER and state.taken and state.taken["base"]:
                return []
        return behind

    def update(self, slice_id, state):
        """GitHub says that it is behind: merge main into it, for `publish` to push. False if that is done, and GitHub is late to see it."""
        if state.reason:  # it has passed without a review: an owner's word for one commit only
            return False
        project, head = self.project, state.heads[-1]
        if slice_id in self.updated and project.settings["merge"] == "owner":  # or main could cost a review with each of its steps
            return False
        project.read()
        if project.claims.get(slice_id) != head:
            raise Stop(FOREIGN)
        if project.git("merge-base", "--is-ancestor", project.main, head, check=False).returncode == 0:
            return False
        merged = project.merge(head, slice_id)
        if not merged:
            raise Stop(f"{TROUBLE['dirty']}, or main has moved a file that it changes")
        self.log.add("taken", slice_id, state.tries, state.taken["cost"], head=merged, base=project.main)
        self.updated.add(slice_id)
        return True

    def held(self, events=None):
        """The claims of this computer whose slices are `ready` on main, in order."""
        return {s.id: state for s in self.project.slices if s.status == "ready" and (state := self.mine(s.id, events))}

    def left(self):
        held = self.held()
        return [s for s in self.project.slices if s.id in held and held[s.id].step not in OVER]

    def claim(self, piece):
        """Only in the log. `attempt` makes the branch when a worker could start, so nothing has to be taken back."""
        if piece not in self.project.choose()[0]:
            return False
        self.log.check_room(self.project.settings["max_usd"], self.project.settings["max_usd_per_day"])
        self.log.add("claim", piece.id, base=self.project.main)
        return True

    def drive(self, piece):
        """Go on with a slice until it is over: True, or has to wait: False."""
        lost = 0  # how often in a row GitHub couldn't be reached
        try:
            while (state := self.log.state(piece.id)) and state.step not in OVER:
                sleep(PAUSE * bool(lost))
                lost += 1
                with suppress(Lost if lost < 5 else ()):
                    self.step(piece, state)
                    lost = 0
            return bool(state)
        except DayIsFull:  # it may be free again tomorrow
            raise
        except NotStarted as e:  # for `status`: the line `ended` belongs to no slice
            self.log.add("waits", piece.id, reason=words(e))
            raise
        except Exception as e:  # one slice's surprise doesn't end the others
            self.log.add("waits", piece.id, reason=words(e))
            say(f"{piece.id} waits: {e}")
            self.prepare()  # this ends it all if the trouble isn't with this slice alone
            return False

    def step(self, piece, state):
        for n in range(5):
            sleep(PAUSE * bool(n))
            how, trouble = self.github.pull(state.pull) if state.pull and state.step != "start" else (None, None)
            if trouble != "unknown" or state.step != "checked":  # before it pays for a review, GitHub gets a moment to know
                break
        if how:
            return self.done(how, piece, state.tries, f"its pull request was {how}")
        if trouble == "dirty" and state.step == "checked":  # a review holds for one commit, and this one can't be merged
            raise Stop(TROUBLE["dirty"])
        if trouble != "behind" or state.step not in ("pr", "checked", "reviewed") or not self.update(piece.id, state):
            again = state.step in ("checked", "reviewed") and self.github.check(state.heads[-1])[1] != "success"  # it was started again
            getattr(self, STEPS["pr" if again else state.step])(piece, state)

    def clear(self, piece, state):
        """The hopper that started this worker was killed. Stop what it left."""
        worker.stop({}, Path(state.place))
        worker.remove(Path(state.place))
        self.failed(piece, state.tries, "hopper was stopped before the try had ended")

    def attempt(self, piece, state):
        """One try, from where the slice's branch is on GitHub: at main, if nothing was pushed yet."""
        project, number = self.project, state.tries + 1
        if state.tries:  # the last one took a while, and main says what this one may be
            project.read()
        check_limit(project.settings, project.review_cap, project.rounds, project.branch)
        wanted, start = project.settings, project.claims.get(piece.id, state.base)
        if state.tries and start not in state.heads:
            raise Stop(FOREIGN)
        if state.tries >= len(tries(wanted)):
            return self.stuck(piece, state)
        model, cap = (tries(wanted)[state.tries][k] for k in ("model", "max_usd"))
        minutes, cost, why, void = wanted["minutes"], None, None, None
        place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()  # the walls want a short path
        try:
            ours = beside.command(wanted, project.files)
            clone, temp = worker.make_clone(project, place, piece.id, state.base, start)
            text, by_copilot = self.prompt(piece, state, clone, start), wanted["worker"] == "copilot"
            if by_copilot:
                argv, env = copilot.start(place, clone, temp, model, cap, self.plugin, wanted, text)
            else:
                argv, env = walls.command(clone, temp, model, cap, wanted["hosts"], self.plugin, wanted["tools"], wanted["local_servers"])
            beside.prepare(ours, project, place)
            if piece.id not in project.claims and not project.claim(piece.id, state.base):
                return self.log.add("lost", piece.id, reason="claimed by another computer")
            opens = ". The worker can reach what listens on this computer, and open ports" * wanted["local_servers"]
            opens += f". Beside it runs `{ours}`" * bool(ours)
            say(f"{piece.id}: try {number} starts, with {model}{' on Copilot' * by_copilot}{opens}")
            ran = f"`{ours}` ran beside the worker." if ours else f"Built with Copilot, model `{model}`." if by_copilot else None
            run = self.log.start(piece.id, number, "worker", cap, minutes, wanted["max_usd_per_day"], str(place), model)
            try:
                helper, more = beside.start(ours, wanted, place)
                done = worker.supervise(argv, clone, {**env, **more}, minutes, text, place, helper)
                cost, why, text, near = copilot.outcome(*done, cap, temp) if by_copilot else (*worker.outcome(*done, cap), worker.last_message(done[1]), None)
                if ours and beside.has_ended(helper):
                    ran += f" But `{ours}` has ended before the worker did."
                    say(f"{piece.id}: `{ours}` has ended before the worker did")
            except NotStarted:
                cost, void = 0, True
                raise
            finally:
                self.log.add("end", piece.id, number, cost, why, void=void, **run)
            if why:
                raise Failed(why)
            head = worker.take_over(clone, place / "copy.git", project.repo, f"hopper/{piece.id}")
            if head == start:
                raise Failed(near or "nothing was committed")
            if not head or project.git("merge-base", "--is-ancestor", start, head, check=False).returncode:
                raise Failed("its commits can't be read, or don't build on where it started")
        except Failed as e:
            return self.failed(piece, number, str(e))
        except walls.WallsError as e:
            raise NotStarted(e) from None
        finally:
            worker.remove(place)
        self.log.add("taken", piece.id, number, cost, head=head, text=text, beside=ran, near=near)

    def done(self, what, piece, number, words, **more):
        self.log.add(what, piece.id, number, **more)
        say(f"{piece.id}: {words}")

    def failed(self, piece, number, reason):
        reason = cut(clean(reason))
        self.done("failed", piece, number, f"try {number} failed: {reason}", reason=reason)

    def prompt(self, piece, state, clone, start):
        text = (f"Use the `build` skill to build slice {piece.id}, {piece.path}. Its plan is merged. You are alone: nobody answers "
                "questions, and you can't start another agent. Stay on this branch, and commit there.\n")
        if state.tries > 1:
            reasons = cut("\n".join(f"Try {number}:\n{reason}" for number, reason in state.failed))
            text += (f"{state.tries} others have failed at this slice. " + ("Their work is gone." if start == state.base else "Their work is on this "
                     "branch.") + " You may correct it, or drop their approach and do it another way. If a reason is wrong, say why in the "
                     f"slice's `## Notes`. The reasons, those of the last try first:\n{reasons}\n")
        elif state.reason:
            text += "An earlier try was refused. " + ("Its work is gone." if start == state.base else "Its work is on this branch: correct "
                    "it. If a reason is wrong, say why in the slice's `## Notes`.") + f" The reasons:\n{state.reason}\n"
        # Claude Code itself reads a file that a prompt names with an at sign, so only hopper's own two have one, and no link does.
        paths = [clone / name for name in ("CLAUDE.md", "AGENTS.md")]
        named = "".join(f"@{path.name}\n" for path in paths if path.is_file() and not path.is_symlink())
        return named + (text + DESCRIPTION).replace("@", "(at)")

    def look(self, piece, base, head):
        """What must not leave this computer, and whether the worker stopped at a decision."""
        changed = self.project.git("diff-tree", "-r", "-z", "--name-only", "--no-renames", base, head).split("\0")
        wrong = [f"changes {path}, which no worker may" for path in changed if TOOL_SETTINGS.fullmatch(path)]
        claimed, stopped, reasons = judge(self.project, head, "--branch", f"hopper/{piece.id}", "--title", self.title(piece))
        if not wrong + reasons and not stopped and piece.id not in claimed:
            wrong = [f"slice {piece.id} is not set to `done`, and no proposed decision says why"]
        return "\n".join(wrong + reasons), stopped

    def title(self, piece, stopped=False):
        """As the usual checks for conventional titles want it. The `fix` in front has servo ask for the proof of a bug fix."""
        begin, subject, end = "stopped at a decision: ", piece.title, f" ({piece.id})"
        if not stopped:
            kind = "fix" if re.match(r"fix\b", subject, re.I) else "feat"
            begin = f"{kind}({re.sub(r'^[0-9]+-', '', Path(piece.path).parent.name)[:100]}): "
            subject = PREFIX.sub("", subject, 1) if PREFIX.match(subject) else subject
            subject = re.sub(r"^fix\s+(?=[^\s:])", "", subject, flags=re.I) if kind == "fix" else subject
            word = re.match(r"\w*", subject)[0]
            if len(word) == 1 or word[1:].islower():  # not JSON, S3 or GitHub
                subject = subject[0].lower() + subject[1:]
            if not re.match("[a-z]", subject):  # the check wants a small letter there
                begin += "slice: "  # not part of the subject, so a long heading isn't cut behind it
        room = LONGEST_TITLE - len(begin + end)
        if len(subject) > room:
            cut = subject[:room - 1]
            subject = (cut.rsplit(" ", 1)[0] if " " in cut else cut) + "…"
        return begin + subject + end

    def body(self, piece, state, decision):
        """hopper's own part comes first, so that nothing in the worker's text can swallow it."""
        head, cost = state.heads[-1], state.taken["cost"]
        page = lambda path: f"{self.url}/blob/{head}/{quote(path)}"  # noqa: E731
        model = f" with {state.models[-1]}" if state.models[-1] else ""
        parts = [f"[Slice {piece.id}]({page(piece.path)}), built by hopper with nobody present: try {state.tries}{model}, "
                 f"{'cost not known' if cost is None else f'${cost:.2f}'}."]
        parts += [state.taken["beside"]] if state.taken.get("beside") else []
        source, kind = f"{self.project.main}:{piece.path}", "slice"
        if decision:
            changed = self.project.git("diff-tree", "-r", "-z", "--name-only", "--no-renames", state.base, head).split("\0")
            path = next(x for x in changed if f"/decisions/adr-{decision}-" in x)
            parts.append(f"The worker changed no code. It proposes [decision {decision}]({page(path)}), which only the owner can accept.")
            source, kind = f"{head}:{path}", "decision"
        text = state.taken["text"]
        text = readable(text) if isinstance(text, str) else ""
        if len(text) >= 100:
            parts.append("The worker wrote the text below, and hopper hasn't checked it.")
        else:
            parts.append(f"The worker left no description. This is how the {kind} begins:")
            text = readable(beginning(self.project.git("cat-file", "blob", source, errors="replace")))
        return "\n\n".join([*parts, cut(harmless(text))])

    def publish(self, piece, state):
        branch, update = f"hopper/{piece.id}", state.taken["base"]
        # Both sides of a merge are on GitHub already. servo judges the two together there, and the next worker starts from it.
        wrong, stopped = ("", None) if update else self.look(piece, state.base, state.heads[-1])
        if wrong:
            return self.failed(piece, state.tries, "\n".join(filter(None, (state.taken.get("near"), wrong))))
        title = self.title(piece, stopped)
        body = None if update else self.body(piece, state, stopped)
        pull = next(iter(self.github.api("GET", f"/pulls?head={self.github.owner}:{branch}&state=open")), None)
        if update and not pull:
            raise Stop("its pull request isn't open any more")
        if pull and not update:  # edited before the push, as an edit starts the job `servo` again
            self.github.api("PATCH", f"/pulls/{pull['number']}", title=title, body=body)
        flag, words = self.project.push(state.heads[-1], piece.id)
        if flag == "!" and update:  # no worker could do better
            raise Stop(f"the remote refused the push of {self.project.branch}, merged into it: {words}")
        if flag == "!":
            return self.failed(piece, state.tries, f"the remote refused the push: {words}")
        if not pull:
            pull = self.github.api("POST", "/pulls", title=title, body=body, head=branch, base=self.project.branch, draft=True)
        if stopped:
            self.github.api("POST", f"/issues/{pull['number']}/labels", labels=["decision"])
        words = f"{self.project.branch} is merged into it" if update else f"try {state.tries} is {pull['html_url']}"
        self.done("stopped" if stopped else "pr", piece, state.tries, words, pr=pull["html_url"], pull=pull["number"])

    def check(self, piece, state):
        job = ended = trouble = reasons = None
        head, name = state.heads[-1], CHECK[0]
        old = state.reruns.get(head)  # the job that hopper asked GitHub to run again
        looks = 1 if "hasn't ended" in (state.waits or "") else POLLS  # an earlier run has waited long enough
        for n in range(looks):
            sleep(PAUSE * bool(n))
            with suppress(Stop if looks > 1 else ()):  # GitHub may be back in a moment
                job, ended, name = self.github.check(head)
                ended = None if job == old else ended  # for a moment GitHub shows only the old run
                trouble = None if job else self.github.pull(state.pull)[1]
            if ended or trouble == "dirty":
                break
            if trouble == "behind" and self.update(piece.id, state):
                return
        if not ended and old and job == old:
            self.rerun(piece, state, 0)
            raise Stop(f"GitHub hasn't started the job `{name}` again: {AGAIN}")
        if not ended:
            why = TROUBLE.get(trouble, "hopper waits for it 60 minutes, and asks once in each later run")
            raise Stop(f"the job `{name}` hasn't ended, or there is none: {why}")
        if ended in NO_VERDICT and old is None:
            return self.restart(piece, state, job, ended, name)
        if ended not in ("success", "failure"):  # again, or skipped, say. GitHub does nothing more by itself
            raise Stop(f"the job `{name}` ended as `{ended}`, which is no verdict: {AGAIN}")
        if ended == "success":
            return state.step == "reviewed" or self.done("checked", piece, state.tries, "the check has passed")
        with suppress(Refused):
            reasons = self.github.refusals(job)
        self.failed(piece, state.tries, reasons or f"the check `{name}` has failed, and its reasons can't be read. Run all that servo.json "
                    "names, and compare the work with the slice again")

    def restart(self, piece, state, job, ended, name):
        """Ask GitHub to run the job again, once for a commit. `drive` then waits for the new run."""
        self.rerun(piece, state, job)  # first: a hopper that is killed here mustn't ask a second time
        try:
            self.github.gh("api", "-X", "POST", f"{self.github.root}/actions/jobs/{job}/rerun")
        except Stop as e:
            self.rerun(piece, state, 0)
            raise Stop(f"the job `{name}` ended as `{ended}`, which is no verdict, and it can't be run again ({e}): {AGAIN}") from None
        say(f"{piece.id}: the job `{name}` ended as `{ended}`, which is no verdict: GitHub is asked to run it again")

    def rerun(self, piece, state, job):
        """In the log as the last line once more, so that it stays the step, for gauge too."""
        self.log.add(state.step, piece.id, state.tries, reason=state.reason, pr=state.pr, pull=state.pull, rerun={state.heads[-1]: job})

    def review(self, piece, state):
        cost, cap, limit = None, self.project.review_cap, self.project.settings["max_usd_per_day"]
        run = self.log.start(piece.id, state.tries, "review", cap, 65, limit)
        say(f"{piece.id}: the review starts")
        try:
            code, out, err = worker.supervise(servo("review", str(state.pull), "--json"), self.project.repo, None, 65)
            answer = json.loads(out)
            cost = answer["cost_usd"] if is_amount(answer["cost_usd"]) else None
            verdict, why = (code, answer["verdict"], answer["commit"] == state.heads[-1]), answer["why"]
            reviewed = answer["round"] > 0
            blockers = "\n".join(["The review found:", *answer["blockers"]])
        except (ValueError, KeyError, TypeError):
            verdict, why = None, f"no clear answer from `servo review`: {last_line(err)}"
        finally:
            self.log.add("end", piece.id, state.tries, cost, **run)
        if verdict == (1, "fail", True):
            return self.failed(piece, state.tries, blockers)
        if verdict != (0, "pass", True):
            raise Stop(f"the review has no verdict: {why}")
        self.done("reviewed", piece, state.tries, f"the review: {why}", reason=None if reviewed else why)

    def finish(self, piece, state):
        """Both are green. The owner merges, or GitHub if main says so now and there was a review."""
        self.project.read()
        other = None
        for n in range(5):  # GitHub may need a moment to see the status
            sleep(PAUSE * bool(n))
            try:
                self.github.gh("pr", "ready", state.pr)
                if state.reason or self.project.settings["merge"] == "owner":
                    for again in range(5):  # one that still runs may end in a moment
                        sleep(PAUSE * bool(again))
                        if not (self.github.others(state.pr) or "").startswith((RUNNING, SILENT)):
                            break
                    return self.log.add("ready", piece.id, state.tries, reason=state.reason)
                seen = self.github.pull(state.pull)[1]
                if seen == "behind" and self.update(piece.id, state):
                    return None
                if seen != "dirty":
                    if other := self.all_green(state):
                        break
                    seen = self.github.pull(state.pull)[1]  # the wait may have been long: what GitHub said before it is stale
                    if seen == "behind" and self.update(piece.id, state):
                        return None
                why = TROUBLE.get(seen, f"it says `{seen}`")
                if seen in ("clean", "has_hooks", "unstable"):  # asked first, as GitHub lets some admins merge what is blocked
                    if self.github.check(state.heads[-1])[1] != "success":
                        return None  # `drive` looks into it
                    # Without these two, GitHub takes the messages of the worker's commits.
                    text = f"Slice {piece.id}, {piece.path}. Built by hopper, checked and reviewed by servo."
                    self.github.api("PUT", f"/pulls/{state.pull}/merge", sha=state.heads[-1], merge_method="squash",
                                    commit_title=f"{self.title(piece)} (#{state.pull})", commit_message=text)
                    break
            except Refused as e:
                why = e
        else:
            raise Stop(f"GitHub refuses it: {why}")
        if other:
            raise Stop(other)
        self.done("merged", piece, state.tries, "merged")
        self.project.push("", piece.id, f"--force-with-lease={CLAIMS}{piece.id}:{state.heads[-1]}")  # GitHub may have been faster

    def all_green(self, state):
        """None once all checks are green in two looks, as GitHub may list a job only when the one before it has ended. Or what is wrong."""
        patient = not (state.waits or "").startswith((RUNNING, SILENT))  # else an earlier run has waited long enough
        green = asked = 0
        while True:
            other = self.github.others(state.pr)
            green, asked = 0 if other else green + 1, asked + 1
            if green == 2 or (other and (other.startswith(FAILED) or not patient or asked >= POLLS)):
                return other  # a green look as the time is up gets its second one
            sleep(PAUSE)

    def stuck(self, piece, state):
        if state.pull:
            models = ", ".join(f"{n} with {model or 'a model that is not known'}" for model, n in Counter(state.models).items())
            self.github.api("POST", f"/issues/{state.pull}/labels", labels=["stuck"])
            self.github.api("POST", f"/issues/{state.pull}/comments", body=f"hopper: {state.tries} tries have failed: {models}. There is no "
                            f"other. The reasons of the last one:\n\n```\n{public(state.reason)}\n```")
        self.log.add("stuck", piece.id, state.tries, reason=state.reason)

    def rows(self):
        """Each slice that is or was claimed, or that can't be started: what it is at, and what happens next."""
        project, events, rows = self.project, self.log.read(), []
        if self.log.unreadable:
            print(f"{self.log.unreadable} lines of the log can't be read, so a cost may be missing", file=sys.stderr)
        passed, ready = project.choose()[1], {s.id for s in project.slices if s.status == "ready"}
        states = {x: self.log.state(x, events) for x in sorted({*project.claims, *passed, *(e["slice"] for e in events if e["slice"])})}
        asked = self.asked(states)  # without an answer it is as the log says
        due = self.due(self.held(events), asked)
        for slice_id, state in states.items():
            tip, (how, trouble) = project.claims.get(slice_id), asked.get(slice_id, (None, None))
            costs = [(e["counts"], e["cost"]) for e in self.log.runs(events) if e["slice"] == slice_id]
            why, then = state and (state.waits or state.reason), f"to have it tried again, delete the branch hopper/{slice_id}"
            if why and why.startswith(CHECKS):  # that was then: GitHub is asked again
                why = state.reason
            other = None
            if state and state.step in ("reviewed", "ready") and not how and tip in state.heads and slice_id not in project.done:
                other = self.github.others(state.pr)
            if trouble in TROUBLE and not how and state.step not in ("stopped", "stuck") and not any(x in (why or "") for x in (TROUBLE[trouble], TROUBLE["dirty"])):
                why = f"{why}; {TROUBLE[trouble]}" if why else TROUBLE[trouble]
            if other:
                why = f"{why}; {other}" if why else other
            if state and ("merged" in (state.step, how) or slice_id in project.done):
                what, why, then = "merged", None, None
            elif not tip or slice_id in project.done:
                why = passed.get(slice_id) or (slice_id in ready and state and state.step == "claim" and state.waits) or None
                what, then, state = "not started", None, None
            elif not state or tip not in state.heads:
                what, then = "changed by somebody" if state else "claimed by another computer", f"hopper leaves it alone; {then}"
            elif how or state.step in OVER:
                what = OVER[how or state.step]
                if not how and state.step == "ready":
                    then = f"{self.advice(state, trouble, slice_id in due[:1], other)}; {then}"
            elif slice_id not in ready:
                what, then = "not finished", f"hopper goes on when it is `ready` on {project.branch} again; {then}"
            else:
                with locked(project.home / f"{slice_id}.lock", wait=False) as free:
                    first = "brings it up to date, and " * (trouble == "behind" and not state.reason)
                    what, then = ("not finished", f"the next `hopper run` {first}goes on") if free else ("being built or reviewed", None)
                    then = f"{then} when that is done" if then and AGAIN in (why or "") else then
                    if free and (other or "").startswith(FAILED) and trouble not in TROUBLE and not state.reason and project.settings["merge"] == "auto":
                        then = "look at that check: the next `hopper run` goes on once it has passed"
            row = {"slice": slice_id, "state": what, "reason": why, "next": then, "tries": state.tries if state else 0,
                   "pr": state and state.pr, "cost_usd": round(sum(x for x, _ in costs), 4),
                   "cost_known": None not in {x for _, x in costs}}
            rows += [row] if what != "not started" or why else []
        return rows

    def advice(self, state, trouble, first, other):
        """What comes next for a pull request that waits for the owner."""
        if trouble == "dirty" or TROUBLE["dirty"] in (state.waits or ""):
            return "solve the conflict"
        if trouble != "behind":
            looks = {FAILED: "look at that check", RUNNING: "wait for that check", SILENT: "look at the checks on GitHub"}
            return next((then for begin, then in looks.items() if (other or "").startswith(begin)), "merge it")
        if state.reason:
            return "bring it up to date yourself, as it has passed without a review"
        return "the next `hopper run` brings it up to date, and has it checked and reviewed again" if first else (
            "hopper brings it up to date when no other one waits that can be merged")

    def missing(self):
        """What `run` misses on this computer, in the words that it stops with. Only `claude --version` is run for it."""
        def system():
            if sys.platform != "darwin":
                raise Stop("hopper needs macOS: the walls around a worker were tried there only")

        def command(line, usual, variable):
            if not shutil.which(name := line()[0]):
                raise Stop(f"the command {name} is not found, so put `{usual}` in your PATH, or name it in ${variable}")
        wrong = []
        for find in (system, worker.find_plugin, lambda: command(servo, "servo", "HOPPER_SERVO"),
                     lambda: command(gh_command, "gh", "HOPPER_GH"), *self.hosts(),
                     lambda: beside.command(self.project.settings, self.project.files)):
            try:
                find()
            except Stop as e:
                wrong.append(str(e))
        return wrong

    def hosts(self):
        """Claude Code is needed for its own workers, and for servo's review."""
        by_copilot = self.project.settings["worker"] == "copilot"
        return [check_claude] * (not by_copilot or bool(self.project.review_cap)) + [lambda: copilot.check(self.project.settings["tools"])] * by_copilot

    def status(self, as_json):
        self.project.read()
        rows, free = self.rows(), self.project.choose()[0]
        used, limit = round(self.log.used(), 4), self.project.settings["max_usd_per_day"]
        if as_json:
            return print(json.dumps({"slices": rows, "next": free[0].id if free else None, "used_today_usd": used, "max_usd_per_day": limit,
                                     "unreadable_lines": self.log.unreadable, "missing": self.missing()}, indent=2))
        for row in rows:
            if row["state"] != "merged":
                print(clean(line(row) + f"\n  next: {row['next']}" * bool(row["next"])))
        for words in self.missing():
            print(clean(words))
        print(clean(f"next slice: {f'{free[0].id}, {free[0].title}' if free else 'none'}") + f"\nused today: ${used:.2f} of ${limit:.2f}")


def line(row):
    spent = f"tries: {row['tries']}, ${row['cost_usd']:.2f}{'' if row['cost_known'] else ' at most'}"
    return ". ".join(x for x in (f"{row['slice']}: {row['state']}", spent * bool(row["tries"]), row["pr"], row["reason"]) if x)
