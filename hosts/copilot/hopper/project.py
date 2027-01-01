"""What main says on the remote: the settings, the slices and the claims. Read in a repository of hopper's own."""

import json
import os
import re
import shlex
import subprocess
from collections import Counter, namedtuple
from contextlib import suppress
from pathlib import Path

from hopper import walls
from hopper.log import Lost, Refused, Stop, is_amount, locked

SLICE = re.compile(r"docs/specs/(\d+)-[^/]+/slice-(\d+[a-z]?)-[^/]*\.md")
CHECK = ("servo", "servo-tests-and-rules")  # what the job of servo's check can be called: servo's decision 0057
CLAIMS = "refs/heads/hopper/"
CLOSED = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
QUIET = [x for setting in ("core.hooksPath=/dev/null", "core.fsmonitor=false", "gc.auto=0", "maintenance.auto=0")
         for x in ("-c", setting)]


def run(*argv, given="", errors="replace", **more):
    try:
        return subprocess.run(argv, input=given, capture_output=True, encoding="utf-8", errors=errors, timeout=900, **more)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Stop(f"{argv[0]} doesn't work: {e}") from None


def last_line(text):
    return (text.strip() or "no reason given").splitlines()[-1]


def git(*args, repo=None, closed=False, check=Stop, around=(), **more):
    """Run git without hooks: as the owner, or with `closed` without any setting of theirs. `check` is what it raises if git fails."""
    env = {k: v for k, v in os.environ.items() if not (closed and k.startswith("GIT_"))}
    env.update(CLOSED if closed else {"GIT_TERMINAL_PROMPT": "0"}, **dict(around))
    done = run("git", *QUIET, *(["-c", "core.bare=true", f"--git-dir={repo}"] if repo else []), *args, env=env, **more)
    if check and done.returncode:
        raise check(f"git {args[0]}: {last_line(done.stderr)}")
    return done.stdout if check else done


def names(value):
    return [x for x in (x.strip(" '\"") for x in value.strip("[]").split(",")) if x]


Slice = namedtuple("Slice", "id path title status tests needs")


def read_slice(path, text):
    first, *rest = (line.strip() for line in text.split("\n"))
    pairs = (x.partition(":") for x in (rest[:rest.index("---")] if first == "---" and "---" in rest else ()))
    front = {key.strip(): value.strip() for key, _, value in pairs}
    title = re.search(r"^#\s+(?:\d+-\d+\w*\s*[:\u2014-]\s*)?(\S.*)$", text, re.M)
    return Slice("-".join(SLICE.fullmatch(path).groups()), path, title[1].strip() if title else Path(path).stem,
                 front.get("status", "").lower(), names(front.get("tests", "")), names(front.get("needs", "[]") or "(nothing named)"))


COPILOT = {  # what differs with "worker": "copilot", ADR-0010
    "model": (lambda v: isinstance(v, str) and re.fullmatch(r"(?=.*\d)[a-z][a-z0-9.-]*", v), "a full model name, such as gpt-6.1-sol"),
    "max_usd": (lambda v: is_amount(v) and v >= 0.3, "at least 0.30 with Copilot, which takes no lower limit"),
    "hosts": (lambda v: v == [], "left out with Copilot"),
    "test_environment": (lambda v: v == {}, "left out with Copilot"),
}


def _texts(value):
    return isinstance(value, list) and all(isinstance(x, str) and x.strip() for x in value)


DEFAULTS = {"escalate": None, "minutes": 30, "hosts": [], "tools": [], "setup": None, "merge": "owner", "local_servers": False, "worker": "claude"}
RULES = {
    "model": (lambda v: isinstance(v, str) and re.search(r"claude-.*\d", v), "a full model name, such as claude-haiku-4-5"),
    "max_usd": (lambda v: is_amount(v) and v >= 0.01, "a number of dollars above 0"),
    "escalate": (lambda v: v is None or isinstance(v, dict), "an object with `model` and `max_usd`"),
    "max_usd_per_day": (lambda v: is_amount(v) and v >= 0.01, "a number of dollars above 0"),
    "minutes": (lambda v: is_amount(v) and v > 0, "a number above 0"),
    "hosts": (_texts, "a list of hosts"),
    "tools": (_texts, "a list of folders"),
    "local_servers": (lambda v: type(v) is bool, "true or false"),
    "setup": (lambda v: v is None or isinstance(v, str) and v.strip(), "a command"),
    "merge": (lambda v: v in ("owner", "auto"), "`owner` or `auto`"),
    "worker": (lambda v: v in ("claude", "copilot"), "`claude` or `copilot`"),
    "test_environment": (lambda v: isinstance(v, dict), "an object with `command`"),
}
SCRIPT = "https://github.com/ramboz/hopper/blob/main/skills/setup/puppeteer.mjs"


# Those reach Claude Code itself, which runs outside the walls
STEERS = re.compile(r"(ANTHROPIC|CLAUDE|NODE|BUN|DYLD|GIT)_.*|PYTHON.*|BASH_ENV|ENV|.*_PROXY")


def _command(value):
    try:
        return bool(shlex.split(value))
    except (ValueError, AttributeError):  # such as a quote that isn't closed
        return False


def _name(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Z0-9_]+", value) and value not in walls.environment(Path("/"))


KINDS = {
    "command": (lambda v: v is None or isinstance(v, str) and _command(v), "a command"),
    "env": (lambda v: v is None or isinstance(v, list) and all(_name(x) and not STEERS.fullmatch(x) for x in v),
            "a list of names in capital letters that hopper doesn't set itself, and that steer no program"),
}


def _wrong(found, rules, inside=""):
    return ([f"`{inside}{k}` is not a setting" for k in found if k not in rules]
            + [f"`{inside}{k}` has to be {what}" for k, (good, what) in rules.items() if not good(found.get(k))])


def settings(text, branch="main"):
    try:
        found = {**DEFAULTS, "test_environment": {}, **json.loads(text)}
    except (ValueError, TypeError, RecursionError):
        raise Stop(f"hopper.json on {branch} is not a JSON object") from None
    rules = {**RULES, **(COPILOT if found["worker"] == "copilot" else {})}
    wrong = _wrong(found, rules)
    if isinstance(found["escalate"], dict):
        wrong += _wrong(found["escalate"], {k: rules[k] for k in ("model", "max_usd")}, "escalate.")
    kinds = found["test_environment"]
    if isinstance(kinds, dict):  # what may run beside a worker: ADR-0008
        if "browser" in kinds:
            wrong.append(f"`test_environment.browser` is gone: use a `command` that starts the browser, such as {SCRIPT}")
        wrong += _wrong({k: v for k, v in kinds.items() if k != "browser"}, KINDS, "test_environment.")
        if kinds.get("command") and found["local_servers"] is not True:
            wrong.append("`test_environment.command` needs `local_servers`: true")
    if wrong:
        raise Stop(f"hopper.json on {branch}: {', '.join(wrong)}")
    return found


def tries(wanted):
    """The model and the cap of each try that a slice can get."""
    return [x for x in (wanted, wanted["escalate"]) if x for _ in range(2)]


def review_rules(text):
    """From servo.json: what a review may cost at most, how many a slice can get, and who may ask for one."""
    cap, rounds, owners = 0, 2, []
    with suppress(ValueError, KeyError, TypeError):  # servo itself says what is wrong with it
        rules = json.loads(text)
        cap = 2 * rules["review"]["max_usd"]  # it asks a second time if it gets no verdict
        rounds = rules["review"].get("rounds", 2)
        owners = [x.lower() for x in rules["owners"]]
    return cap, rounds, owners


def check_limit(wanted, review_cap, rounds, branch="main"):
    if max(review_cap, *(x["max_usd"] for x in tries(wanted))) > wanted["max_usd_per_day"]:
        raise Stop(f"hopper.json on {branch}: `max_usd_per_day` has to be at least `max_usd`, also that of `escalate`, and at least twice the "
                   "`max_usd` of a review in servo.json, as servo may ask twice")
    if review_cap and is_amount(rounds) and rounds < len(tries(wanted)):  # servo itself refuses what is no number
        raise Stop(f"`rounds` of the review in servo.json has to be at least {len(tries(wanted))} on {branch}, as hopper.json gives a slice that "
                   "many tries, and each may need a review")


class Project:
    def __init__(self):
        common = git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()
        self.home, self.repo = Path(common, "hopper"), Path(common, "hopper/repo.git")
        self.home.mkdir(exist_ok=True)
        with locked(self.home / "repo.lock"):
            git("init", "-q", "--bare", "--template=", str(self.repo), closed=True)
            self.git("config", "include.path", f"{common}/config")  # the remote, and how the owner logs in there
            self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        self.claims, self.slices, self.done = {}, [], set()

    def git(self, *args, **more):
        return git(*args, repo=self.repo, **more)

    def read(self):
        with locked(self.home / "repo.lock"):
            found = [x.split("\t") for x in self.git("ls-remote", "--symref", "origin", "HEAD", CLAIMS + "*", check=Lost).splitlines()]
            self.claims = {name[len(CLAIMS):]: tip for tip, name in found if name.startswith(CLAIMS)}
            default = next((what[16:] for what, _ in found if what.startswith("ref: refs/heads/")), "")
            self.branch = os.environ.get("HOPPER_BRANCH") or default  # another one for a pilot
            if not self.branch or self.branch.startswith("hopper/"):  # those are the claims, and hopper pushes to them
                raise Stop(f"{self.branch} is a claim, so $HOPPER_BRANCH can't name it" if self.branch else "origin has no default branch")
            self.git("fetch", "-q", "--no-tags", "--no-filter", "--no-recurse-submodules", "--no-write-fetch-head", "--refmap=",
                     "origin", f"+refs/heads/{self.branch}:refs/heads/{self.branch}", check=Lost)
            self.main = self.git("rev-parse", f"refs/heads/{self.branch}").strip()
        listed = (x.partition("\t") for x in self.git("ls-tree", "-r", "-z", self.main).split("\0") if x)
        self.files = {path: about.split()[2] for about, _, path in listed if about.startswith("100")}  # no links
        wanted = [p for p in self.files if p in ("hopper.json", "servo.json") or SLICE.fullmatch(p)]
        data = self.git("cat-file", "--batch", given="".join(f"{self.files[p]}\n" for p in wanted),
                        errors="surrogateescape").encode("utf-8", "surrogateescape")
        texts = {}
        for path in wanted:
            about, _, data = data.partition(b"\n")
            size = int(about.split()[2])
            texts[path], data = data[:size].decode("utf-8-sig", "replace"), data[size + 1:]
        if missing := {"hopper.json", "servo.json"} - texts.keys():
            raise Stop(f"not set up: there is no {' and no '.join(sorted(missing))} on {self.branch}")
        self.settings = settings(texts.pop("hopper.json"), self.branch)
        servo = texts.pop("servo.json")
        if '"hopper/' not in servo:
            raise Stop(f"servo.json on {self.branch}: `workers` has to name `hopper/**`, or servo doesn't hold workers to their rules")
        self.review_cap, self.rounds, self.owners = review_rules(servo)
        found = (read_slice(path, text) for path, text in texts.items())
        self.slices = sorted(found, key=lambda s: (*map(int, re.findall(r"\d+", s.id)), s.id))
        self.done = {s.id for s in self.slices if "done" in s.status.split()}

    def choose(self):
        """The slices that can be started, in order, and why each other ready one can't."""
        ids = Counter(s.id for s in self.slices)
        free, passed = [], {}
        for s in self.slices:
            why = ["two slices have this id"] * (ids[s.id] > 1) + ["no `tests:`"] * (not s.tests)
            why += [f"{self.branch} has no {t}" for t in s.tests if t not in self.files]
            why += [f"waits for {n}" if n in ids else f"needs {n}, which doesn't exist" for n in s.needs if n not in self.done]
            why += ["claimed"] * (s.id in self.claims)
            if s.status == "ready" and why:
                passed[s.id] = why[0]
            elif s.status == "ready":
                free.append(s)
        return free, passed

    def merge(self, head, slice_id):
        """A commit that merges main into `head`, or None if they conflict. An empty repository with the same objects makes it: with no settings
        and no attributes there, no merge driver, filter or hook can run, neither the project's nor the owner's. A file that main has moved is
        a conflict if the worker changed it: git would take the change along, into .github/ for one, where no worker may write. Before 2.50 it
        does so whatever `merge.renames` says, so the result is looked at too: what differs from one side has to be what the other changed."""
        empty, around = str(self.home / "empty.git"), {"GIT_OBJECT_DIRECTORY": f"{self.repo}/objects"}

        def changed(a, b):
            return set(git("diff-tree", "-r", "-z", "--name-only", "--no-renames", "--ignore-submodules=none", a, b, repo=empty, closed=True,
                           around=around, errors="surrogateescape").split("\0"))

        with locked(self.home / "repo.lock"):
            git("init", "-q", "--bare", "--template=", empty, closed=True)
            done = git("-c", "core.attributesFile=/dev/null", "-c", "merge.renames=false", "merge-tree", "--write-tree", "--no-messages", head,
                       self.main, repo=empty, closed=True, check=False, around=around)
            if done.returncode not in (0, 1):
                raise Stop(f"git merge-tree: {last_line(done.stderr)}")
            if done.returncode:
                return None
            tree = done.stdout.strip()
            for base in git("merge-base", "--all", head, self.main, repo=empty, closed=True, around=around).split():
                if changed(self.main, tree) - changed(base, head) or changed(head, tree) - changed(base, self.main):
                    return None
            commit = git("-c", "user.name=hopper", "-c", "user.email=hopper@hopper.invalid", "commit-tree", "-p", head, "-p", self.main,
                         "-m", f"Merge {self.branch} into hopper/{slice_id}", tree, repo=empty, closed=True, around=around).strip()
            self.git("update-ref", f"refs/taken/hopper/{slice_id}", commit)
        return commit

    def push(self, what, slice_id, *more):
        """Push to a slice's branch. Returns git's flag, `*` new, ` ` moved on, `-` gone, `=` as it was, `!` refused, and its words."""
        ref = CLAIMS + slice_id
        done = self.git("push", "--porcelain", "--no-follow-tags", *more, "origin", f"{what}:{ref}", check=False)
        for line in done.stdout.splitlines():
            if f":{ref}\t" in line:
                self.claims.update({slice_id: what} if what and line[0] != "!" else {})
                return line[0], line.split("\t")[2]
        raise (Lost if slice_id in self.claims else Stop)(f"can't push hopper/{slice_id}: {last_line(done.stderr)}")  # a second claim would find the first

    def claim(self, slice_id, base):
        """Create the slice's branch. False if somebody else has: the server decides."""
        flag, words = self.push(base, slice_id, f"--force-with-lease={CLAIMS}{slice_id}:")  # it must not exist
        if flag == "!" and not self.git("ls-remote", "origin", CLAIMS + slice_id):
            raise Stop(f"can't claim {slice_id}: {words}")
        return flag == "*"


def gh_command():
    try:
        return shlex.split(os.environ.get("HOPPER_GH", "")) or ["gh"]
    except ValueError as e:
        raise Stop(f"$HOPPER_GH can't be read: {e}") from None


# Why a pull request with both of servo's results isn't to be merged yet. Each of the three begins a reason.
FAILED, RUNNING, SILENT = "a check has failed: ", "a check hasn't ended: ", "GitHub doesn't say how the other checks are"
CHECKS = (FAILED, RUNNING, SILENT)
GREEN = ("SUCCESS", "SKIPPED", "NEUTRAL")


def one_check(x, n):
    """Its name, which others it replaces, how new it is, and how it is: 0 green, 1 still runs, 2 has failed."""
    if x["__typename"] == "CheckRun":
        name, ended, start = x["name"], x["status"] == "COMPLETED", x.get("startedAt") or ""
        group, when = x.get("workflowName") or "", (not ended and start in ("", "0001-01-01T00:00:00Z"), start)
        how = 1 if not ended else 0 if x["conclusion"] in GREEN else 2
    elif x["__typename"] == "StatusContext":
        name, group, when = x["context"], n, ()  # a status replaces none
        how = 0 if x["state"] in GREEN else 1 if x["state"] in ("PENDING", "EXPECTED") else 2
    else:
        raise ValueError(x["__typename"])
    if not isinstance(name, str):
        raise ValueError(name)
    return (name, group), (when, how)


class GitHub:
    """Pull requests, through the REST API with the owner's `gh`."""
    def __init__(self, url):
        found = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", url.strip())
        self.owner, name = found.groups() if found else ("{owner}", "{repo}")  # gh fills these in, for an ssh alias say
        self.root = f"repos/{self.owner}/{name}"

    def gh(self, *args, **more):
        done = run(*gh_command(), *args, **more)
        if done.returncode:
            lost = re.search(r'^((Get|Post|Put|Patch) "https?:|error connecting to )', done.stderr, re.M)  # else GitHub has answered
            raise (Lost if lost else Refused)(f"GitHub, {' '.join(args[:4])}: {last_line(done.stderr)}")
        return done.stdout

    def api(self, method, path="", **data):
        return json.loads(self.gh("api", "-X", method, self.root + path, *(["--input", "-"] if data else []), given=json.dumps(data)))

    def pull(self, number):
        """How a pull request was closed, "merged" or "closed", or None. And what GitHub thinks of merging it."""
        pull = self.api("GET", f"/pulls/{number}")
        how = None if pull["state"] == "open" else "merged" if pull.get("merged") else "closed"
        return how, "dirty" if pull.get("mergeable") is False else pull.get("mergeable_state")

    def others(self, pr):
        """What stands in the way among all checks of a pull request, or None if all are green. What isn't known is no pass."""
        newest, unread = {}, True
        with suppress(Stop, ValueError, KeyError, TypeError):
            found = json.loads(self.gh("pr", "view", pr, "--json", "statusCheckRollup"))["statusCheckRollup"]
            unread = not found
            for n, x in enumerate(found):
                try:
                    key, new = one_check(x, n)
                    newest[key] = max(newest.get(key, new), new)  # of two that started together, the worse one
                except (ValueError, KeyError, TypeError, AttributeError):
                    unread = True
        for how, begin in ((2, FAILED), (1, RUNNING)):
            if names := sorted({key[0] for key, new in newest.items() if new[1] == how}):
                return begin + ", ".join(f"`{x}`" for x in names)
        return SILENT if unread else None

    def closed(self, branch, commit):  # the numbers of its closed pull requests from this commit
        found = self.api("GET", f"/pulls?head={self.owner}:{branch}&state=closed")
        return [x["number"] for x in found if x["head"]["sha"] == commit]

    def check(self, commit):
        """The last run of servo's job for this commit, how it ended in GitHub's words, or None if it hasn't, and the name of the job."""
        page, found = 0, []
        while len(found) == page * 100:  # GitHub gives 100 at a time
            page += 1
            found += self.api("GET", f"/commits/{commit}/check-runs?per_page=100&page={page}")["check_runs"]
        last = max((x for x in found if x["name"] in CHECK and x["app"]["slug"] == "github-actions"), key=lambda x: x["id"], default={})
        return last.get("id"), last.get("conclusion"), last.get("name", CHECK[0])

    def refusals(self, job):
        """What servo refused, from the log of its job."""
        lines, taken = [], False
        for line in self.gh("api", f"{self.root}/actions/jobs/{job}/logs").split("\n"):
            line = re.sub(r"^\ufeff?\S+Z ", "", line)  # the time
            taken = line.startswith(("FAILED ", "NOT KNOWN ")) or (taken and line.startswith("  | "))
            lines += [line] if taken else []
        return "\n".join(lines[:40])
