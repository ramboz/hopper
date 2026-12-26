"""`hopper run`: the way of a slice."""

import json
import os
import re
import shlex

from hopper import walls, worker
from hopper.github import GitHub
from hopper.log import Log, NotStarted, Stop, locked
from hopper.project import Project, last_line, run

# Never pushed, whatever servo.json says. A name also stands for all below it, and many disks don't care about letter case.
TOOL_SETTINGS = re.compile(r"((.*/)?(\.claude|\.mcp\.json)|\.github|servo\.json|hopper\.json)(/.*)?", re.I | re.S)


class Failed(Exception):
    """The try has failed. The reasons are for the next worker, one on each line."""


def say(text):
    print(f"hopper: {text}", flush=True)


def judge(project, head, *more):
    """Ask `servo check --static`. Returns the claimed slices, whether the worker stopped, and what is wrong: only a clear yes is a yes."""
    done = run(*shlex.split(os.environ.get("HOPPER_SERVO") or "servo"), "check", "--static", "--json",
               "--base", project.main, "--head", head, *more, cwd=project.repo)
    try:
        answer = json.loads(done.stdout)
        wrong = [x.strip() for x in answer["reasons"]]
        if wrong or (done.returncode, answer["verdict"], answer["static"]) == (3, "pass", True):
            return answer["claims"]["slices"], bool(answer["stopped"]), wrong
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return [], False, [f"servo gave no clear answer (exit {done.returncode}): {last_line(done.stderr)}"]


class Hopper:
    def __init__(self):
        self.project = Project()
        self.log, self.plugin = Log(self.project.home), worker.find_plugin()
        # Both are free, and show that servo.json, servo and the login are right before anything is spent.
        if wrong := judge(self.project, self.project.main)[2]:
            raise Stop(f"servo check doesn't work on {self.project.branch}: {'; '.join(wrong)}")
        self.github = GitHub(self.project.git("remote", "get-url", "origin"))

    def run(self):
        """Take the next slice, and make one try at it."""
        project, wanted = self.project, self.project.settings
        free, passed = project.choose()
        for slice_id, why in passed.items():
            say(f"{slice_id}: {why}")
        for piece in free:
            with locked(project.home / f"{piece.id}.lock", wait=False) as mine:
                self.log.check_room(wanted["max_usd"], wanted["max_usd_per_day"])
                if self.log.unreadable:
                    say(f"{self.log.unreadable} lines of the log can't be read, and any cost in them is not counted")
                if mine:
                    self.log.add("claim", piece.id, base=project.main)  # before the push: killed in between, it is still ours
                    if project.claim(piece.id):
                        return self.first_try(piece)
                    self.log.add("lost", piece.id, reason="claimed by another hopper")
                say(f"{piece.id}: another hopper has it")
        say("nothing to start")

    def first_try(self, piece):
        say(f"{piece.id}: claimed, building it")
        try:
            say(f"{piece.id}: {self.attempt(piece, 1, self.project.main)}")
        except NotStarted as e:
            self.project.release(piece.id, self.project.main)
            self.log.add("released", piece.id, reason=str(e))
            raise
        except Failed as e:
            say(f"{piece.id}: try 1 failed: {e}")

    def attempt(self, piece, number, base, start=None, reasons=None):
        """One try, from `base` on main, or from `start` on the slice's branch. Returns the address of the pull request."""
        with worker.workplace() as place:
            try:
                cost = self.work(place, piece, number, base, start, reasons)
                head = worker.take_over(place / "clone", place / "copy.git", self.project.repo, f"hopper/{piece.id}")
                stopped = self.look(piece, base, start or base, head)
            except Failed as e:
                self.log.add("failed", piece.id, number, reason=str(e))
                raise
        return self.publish(piece, number, cost, head, stopped)

    def work(self, place, piece, number, base, start, reasons):
        wanted, cost, why = self.project.settings, None, None
        text = (f"Use the `build` skill to build slice {piece.id}, {piece.path}. Its plan is merged. You are alone: nobody answers "
                "questions, and you can't start another agent. Stay on this branch, and commit there.\n")
        if reasons:
            text += f"An earlier try was refused. Its work is {'on this branch' if start else 'gone'}. The reasons:\n{reasons}\n"
        # Claude Code itself reads a file that a prompt names with an at sign, so only hopper's own two have one.
        named = "".join(f"@{name}\n" for name in ("CLAUDE.md", "AGENTS.md") if name in self.project.files)
        text = named + text.replace("@", "(at)")
        try:
            clone, temp = worker.make_clone(self.project, place, piece.id, base, start or base)
            argv, env = walls.command(clone, temp, wanted["model"], wanted["max_usd"], wanted["hosts"], self.plugin, wanted["tools"])
        except (walls.WallsError, Stop) as e:
            raise NotStarted(e) from None
        name = self.log.start(piece.id, number, wanted["max_usd"], wanted["minutes"], wanted["max_usd_per_day"])
        try:
            cost, why = worker.outcome(*worker.supervise(argv, clone, env, wanted["minutes"], text), wanted["max_usd"])
        except NotStarted:
            cost = 0
            raise
        finally:
            self.log.add("end", piece.id, number, cost, why, run=name)
        if why:
            raise Failed(why)
        return cost

    def look(self, piece, base, start, head):
        """Refuse what must not leave this computer. Returns whether the worker stopped at a decision."""
        if head == start:
            raise Failed("nothing was committed")
        git = self.project.git
        if not head or git("merge-base", "--is-ancestor", start, head, check=False).returncode:
            raise Failed("its commits can't be read, or don't build on where it started")
        changed = git("diff-tree", "-r", "-z", "--name-only", "--no-renames", base, head).split("\0")
        wrong = [f"changes {path}, which no worker may" for path in changed if TOOL_SETTINGS.fullmatch(path)]
        claimed, stopped, reasons = judge(self.project, head, "--branch", f"hopper/{piece.id}", "--title", self.title(piece))
        if not wrong + reasons and not stopped and piece.id not in claimed:
            wrong = [f"slice {piece.id} is not set to `done`, and no proposed decision says why"]
        if wrong + reasons:
            raise Failed("\n".join(wrong + reasons))
        return stopped

    def title(self, piece, stopped=False):
        kind = "stopped at a decision" if stopped else "fix" if re.match(r"fix\b", piece.title, re.I) else "feat"
        return f"{kind}: {piece.title} ({piece.id})"

    def publish(self, piece, number, cost, head, stopped):
        flag, words = self.project.push(head, piece.id)
        if flag not in " *":
            raise Stop(f"can't push hopper/{piece.id}: {words}")
        self.log.add("pushed", piece.id, number, head=head)
        body = (f"Slice {piece.id}, `{piece.path}`: try {number}, {'cost not known' if cost is None else f'${cost:.2f}'}.\n\n"
                + "The worker changed no code. It proposes a decision, which only the owner can accept.\n\n" * stopped
                + "Built by hopper with nobody present. No person has looked at it yet.")
        pull = self.github.draft(f"hopper/{piece.id}", self.project.branch, self.title(piece, stopped), body)
        if stopped:
            self.github.api("POST", f"/issues/{pull['number']}/labels", labels=["decision"])
        self.log.add("pr", piece.id, number, pr=pull["html_url"], pull=pull["number"], stopped=stopped)
        return pull["html_url"]
