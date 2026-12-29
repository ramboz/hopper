"""A project on a stand-in for GitHub, and stand-ins for the programs that hopper calls. No login, no network."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.environ.pop("HOPPER_BRANCH", None)  # that of whoever runs a pilot, and the tests
os.environ.pop("CLAUDE_CONFIG_DIR", None)  # or their plugins would be found
MODEL = "claude-haiku-4-5"
HOPPER = {"model": MODEL, "max_usd": 2.0, "max_usd_per_day": 10.0}
SERVO = {"checks": {"unit": "true"}, "run_tests": "true {report} {files}", "owner_files": ["servo.json", "acceptance/**"],
         "docs": ["docs/**"], "owners": ["Bob"], "tests": ["tests/**"], "workers": ["hopper/**"]}
REVIEW = {"model": MODEL, "max_usd": 0.5}
GIT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}

# What the stand-in for Claude Code answers when hopper asks for its version.
VERSION = "2.1.339"

# Runs act.py beside it, which plays the worker: `cost`, `subtype` and `code` may be set, or `build()` called. Asked for its version, it says
# what version.json beside it has, and that is no call.
CLAUDE = '''
import json, os, pathlib, re, subprocess, sys, time
here = pathlib.Path(__file__).resolve().parent
if sys.argv[1:] == ["--version"]:
    text, code = json.loads((here / "version.json").read_text())
    print(text)
    sys.exit(code)
prompt = sys.stdin.read()
def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()
def write(path, text):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(text)
def commit(message="work"):
    git("add", "-A"); git("commit", "-qm", message)
def build():
    path = re.search(r"docs/specs/\\S+?\\.md", prompt).group()
    write(path, pathlib.Path(path).read_text().replace("status: ready", "status: done"))
    write("code.py", "x = 2\\n" if pathlib.Path("code.py").exists() else "x = 1\\n")
    commit()
with (here / "calls.jsonl").open("a") as f:
    f.write(json.dumps({"prompt": prompt, "argv": sys.argv[1:], "cwd": os.getcwd(), "env": dict(os.environ),
                        "git": {k: git(*k.split()) for k in ("remote", "branch --format=%(refname:short)=%(objectname)",
                                "rev-list --count HEAD", "status --short", "symbolic-ref HEAD")},
                        "files": sorted(os.listdir())}) + "\\n")
cost, subtype, code, say = 0.25, "success", 0, "done"
print(json.dumps({"type": "system", "subtype": "init"}), flush=True)
exec((here / "act.py").read_text())
if subtype:
    print(json.dumps({"type": "assistant"}))
    print(json.dumps({"type": "result", "subtype": subtype, "is_error": subtype != "success" or code != 0,
                      "total_cost_usd": cost, "result": say}))
sys.exit(code)
'''

# Keeps pull requests in github.json beside it, and merges into the remote. gh.py beside it may change `answer`, or `refuse(why)`.
# Asked for the `statusCheckRollup` of a pull request, all its checks, it says that all is well. others.py beside it may change that `answer`, a list,
# or `refuse(why)`: it knows the pull request `number`, its `commit`, and `asked`, how often this was asked for that commit. It is no call, as it
# changes nothing, and stands in others.jsonl.
GH = '''
import fcntl, json, os, pathlib, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
def refuse(why):
    sys.exit(f"gh: {why}")
if (here / "gh-broken").exists():
    refuse("To get started with GitHub CLI, please run:  gh auth login")
def git(*args):
    return subprocess.run(["git", *args], cwd=here.parent / "remote.git", check=True, capture_output=True, text=True).stdout.strip()
state = here / "github.json"
lock = open(here / "gh.lock", "w")  # several hoppers may ask at once
fcntl.flock(lock, fcntl.LOCK_EX)
def save():
    (here / "github.new").write_text(json.dumps(data))
    (here / "github.new").replace(state)
data = json.loads(state.read_text()) if state.exists() else {"calls": [], "pulls": []}
args = sys.argv[1:]
if args[:2] == ["pr", "view"]:
    assert args[args.index("--json") + 1] == "statusCheckRollup", args
    number = int(next(a for a in args[2:] if a.split("/")[-1].isdigit()).split("/")[-1])
    commit = git("rev-parse", data["pulls"][number - 1]["head"])
    with (here / "others.jsonl").open("a+") as f:
        f.write(json.dumps([number, commit]) + "\\n")
        f.seek(0)
        asked = sum(json.loads(x) == [number, commit] for x in f)
    def check(name, how="SUCCESS", workflow="CI", minute=0):  # how it ended, or its status if it hasn't
        ended = how not in ("QUEUED", "IN_PROGRESS", "WAITING", "PENDING", "REQUESTED")
        return {"__typename": "CheckRun", "name": name, "workflowName": workflow, "status": "COMPLETED" if ended else how, "conclusion": how if ended else "",
                "startedAt": f"2026-12-26T10:{minute:02}:00Z", "completedAt": "2026-12-26T11:00:00Z", "detailsUrl": "https://github.example/job"}
    def status(context, state="SUCCESS"):
        return {"__typename": "StatusContext", "context": context, "state": state, "startedAt": "2026-12-26T10:00:00Z", "targetUrl": ""}
    answer = [check("servo", workflow="servo"), check("unclaimed", "SKIPPED", "servo"), status("servo-review")]
    if (here / "others.py").exists():
        exec((here / "others.py").read_text())
    print(json.dumps({"statusCheckRollup": answer}))
    sys.exit()
if args[:2] == ["pr", "ready"]:
    method, path, parts, sent = "READY", args[2], ["ready", args[2].split("/")[-1]], None
else:
    assert args.pop(0) == "api", args
    method = args[args.index("-X") + 1] if "-X" in args else "GET"
    path = next(a for a in args if a.startswith("repos/") or a == "user")
    parts = path.split("?")[0].split("/")[3:]
    sent = json.loads(sys.stdin.read()) if "--input" in args else None
data["calls"].append([method, path, sent])
save()
kill = (here / "kill-at").read_text().split() if (here / "kill-at").exists() else ["0", ""]
def die(when):  # hopper is killed as it asks for this
    if kill == [str(len(data["calls"])), when]:
        os.kill(os.getppid(), 9)
        os._exit(1)
die("before")
pull = data["pulls"][int(parts[1]) - 1] if len(parts) > 1 and parts[1].isdigit() else None
answer, merge = {}, False
if path == "user":
    answer = {"login": "bob"}
elif not parts:
    answer = {"permissions": {"push": True}, "html_url": "https://github.example/bob/shop"}
elif parts == ["pulls"] and method == "GET":
    head = path.split("head=")[1].split("&")[0].split(":")[1]
    answer = [p for p in data["pulls"] if p["head"] == head and p["state"] == "open"]
elif parts == ["pulls"]:
    n = len(data["pulls"]) + 1
    answer = {**sent, "number": n, "html_url": f"https://github.example/pull/{n}", "labels": [], "comments": [], "state": "open"}
    data["pulls"].append(answer)
elif parts[0] == "ready":
    if pull["state"] != "open":
        refuse("Pull request is closed. Only draft pull requests can be marked as ready for review")
    pull["draft"] = False
elif parts[0] == "pulls" and parts[2:] == ["merge"]:
    if pull["draft"] or sent["sha"] != git("rev-parse", pull["head"]):
        refuse("Head branch was modified. Review and try the merge again. (HTTP 409)")
    merge = True
elif parts[0] == "pulls" and method == "GET":
    answer = {**pull, "mergeable_state": "draft" if pull["draft"] else "clean"}
elif parts[0] == "pulls":
    pull.update(sent)
    answer = pull
elif parts[0] == "issues":
    pull[parts[2]] += sent["labels"] if parts[2] == "labels" else [sent["body"]]
elif parts[0] == "commits":
    answer = {"check_runs": [{"id": 7, "name": "servo", "conclusion": "success", "app": {"slug": "github-actions"}}]}
elif parts[:2] == ["actions", "jobs"]:
    answer = ""
else:
    refuse(f"not known here: {args}")
if (here / "gh.py").exists():
    exec((here / "gh.py").read_text())
if merge:
    main = git("symbolic-ref", "--short", "HEAD")
    tree = git("merge-tree", "--write-tree", main, pull["head"])
    git("update-ref", f"refs/heads/{main}", git("commit-tree", "-p", main, "-m", pull["title"], tree))
    pull.update(state="closed", merged=True)
save()
die("after")
print(answer if isinstance(answer, str) else json.dumps(answer))
'''

# As `servo check --static` and `servo review` answer when nothing is wrong. servo.py beside it may change `answer` and `code`.
SERVO_STAND_IN = '''
import json, pathlib, re, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
assert args[:3] == ["check", "--static", "--json"] or (args[0], args[2:]) == ("review", ["--json"]), args
given = dict(zip(args[3::2], args[4::2])) if args[0] == "check" else {"review": int(args[1])}
with (here / "servo-calls.jsonl").open("a") as f:
    f.write(json.dumps(given) + "\\n")
def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout
if "review" in given:
    pull = json.loads((here / "github.json").read_text())["pulls"][given["review"] - 1]
    commit = git("ls-remote", "origin", "refs/heads/" + pull["head"]).split()[0]
    answer = {"verdict": "pass", "why": "pass in round 1 of 2", "blockers": [], "cost_usd": 0.1, "round": 1, "stuck": False, "commit": commit}
    given.update({"--base": commit, "--head": commit})
changed = git("diff", "--name-only", given["--base"], given["--head"]).split()
done = [re.sub(r".*/(\\d+)-.*/slice-(\\d+)-.*", r"\\1-\\2", p) for p in changed
        if "/slice-" in p and "status: done" in git("show", given["--head"] + ":" + p)]
stopped = [p for p in changed if "/decisions/" in p]
if "review" not in given:
    answer = {"verdict": "pass", "static": True, "claims": {"slices": done, "fix": False}, "reasons": [], "not_checked": [],
              "stopped": "0007" if stopped and stopped == changed else None}
code = 0 if "review" in given else 3
extra = here / "servo.py"
if extra.exists():
    exec(extra.read_text())
print(answer if isinstance(answer, str) else json.dumps(answer))
sys.exit(code)
'''


# hopper itself runs these tests too, when it has a worker build a slice. The walls around that worker close /tmp, `ps` and every port. There,
# hopper gets another folder and a `ps` that sees nothing, and the tests in NEEDS_MORE are skipped. servo runs all of them on GitHub.
BEHIND_WALLS = """import os, tempfile
from hopper import walls
tempfile.mkdtemp = (lambda make: lambda suffix=None, prefix=None, dir=None: make(suffix, prefix, dir if dir != "/tmp" else None))(tempfile.mkdtemp)
walls.LONGEST_TMP = len(os.path.realpath(tempfile.gettempdir())) + 20
"""
NEEDS_MORE = {
    # hopper has to see the processes that a worker left
    "test_a_worker_that_is_left_over_is_stopped_and_counts", "test_a_worker_that_is_left_over_is_stopped_though_the_pull_request_is_closed",
    "test_out_of_time_stops_everything_that_the_worker_started", "test_what_still_runs_after_a_good_end_is_stopped_too",
    "test_a_stopped_hopper_stops_its_worker_and_counts_the_cap", "test_a_second_signal_does_not_save_the_worker",
    "test_a_signal_as_the_time_is_up_does_not_save_the_worker", "test_the_time_goes_on_while_the_computer_sleeps",
    # prove.py opens a port
    "test_good_settings_pass", "test_what_is_wrong_is_said", "test_it_says_what_it_is_doing_and_how_long_each_part_took",
    "test_a_command_that_never_ends_is_told_from_one_that_never_ran", "test_the_checks_behind_the_walls_run_with_the_projects_setting",
    "test_a_check_that_fails_behind_the_walls_names_the_setting_if_it_is_off", "test_a_check_that_fails_outside_the_walls_does_not",
    "test_the_pretend_slice_has_a_spec_like_a_real_one"}


def _walled():
    try:
        os.rmdir(tempfile.mkdtemp(dir="/tmp"))
    except PermissionError:
        return True
    return False


WALLED = _walled()
if WALLED:
    exec(BEHIND_WALLS)


def pytest_collection_modifyitems(items):
    for item in items:
        if WALLED and item.originalname in NEEDS_MORE:
            item.add_marker(pytest.mark.skip(reason="needs more than the walls around a worker let through"))


# hopper, but without the pauses between its questions to GitHub, and on a Mac, whatever this is: servo runs these tests on Ubuntu.
QUICK = BEHIND_WALLS * WALLED + """import os, sys
import hopper.run
from hopper.cli import main
sys.platform = os.environ.get("TEST_PLATFORM", "darwin")
hopper.run.PAUSE, hopper.run.POLLS = 0, 3
sys.exit(main(sys.argv[1:]))"""


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, env={**os.environ, **GIT}, check=True, capture_output=True, text=True).stdout.strip()


def a_slice(status="ready", tests="acceptance/test_a.py", needs=None, title="A thing"):
    lines = [f"status: {status}"] + [f"{k}: {v}" for k, v in (("tests", tests), ("needs", needs)) if v is not None]
    return "\n".join(["---", *lines, "---", "", f"# 001-01: {title}", "", "## Acceptance Criteria", "", "1. It is there.", ""])


class World:
    """`bare` is the remote, `work` the owner's checkout. `plan` puts files on main."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.bare, self.seed, self.work, self.bin = (tmp / name for name in ("remote.git", "seed", "work", "bin"))
        self.bin.mkdir()
        for name, text in (("claude", CLAUDE), ("gh", GH), ("servo", SERVO_STAND_IN)):
            (self.bin / name).write_text(f"#!{sys.executable}\n{text}")
            (self.bin / name).chmod(0o755)
        (self.bin / "lsof").symlink_to("/usr/bin/true")  # the real one takes long, and only one test needs it
        if WALLED:
            (self.bin / "ps").symlink_to("/usr/bin/true")
        self.act("build()")
        self.version(f"{VERSION} (Claude Code)")
        self.plugin = tmp / "plugin"
        (self.plugin / ".claude-plugin").mkdir(parents=True)
        (self.plugin / ".claude-plugin/plugin.json").write_text('{"name": "jig-lean"}')
        git("init", "-q", "--bare", "-b", "main", str(self.bare), cwd=tmp)
        git("init", "-q", "-b", "main", str(self.seed), cwd=tmp)
        git("remote", "add", "origin", str(self.bare), cwd=self.seed)
        self.plan({"hopper.json": HOPPER, "servo.json": SERVO, "acceptance/test_a.py": "", "CLAUDE.md": "@AGENTS.md\n"})
        git("clone", "-q", str(self.bare), str(self.work), cwd=tmp)
        self.env = {**os.environ, **GIT, "PYTHONPATH": str(ROOT), "PATH": f"{self.bin}:{os.environ['PATH']}",
                    "HOPPER_JIG": str(self.plugin), "HOPPER_GH": str(self.bin / "gh"), "HOPPER_SERVO": str(self.bin / "servo")}

    def plan(self, files):
        """Files on main: text, data for JSON, or None to delete. `001-01` stands for the path of that slice."""
        for name, what in files.items():
            path = self.seed / (self.path(name) if name[0].isdigit() else name)
            path.parent.mkdir(parents=True, exist_ok=True)
            if what is None:
                path.unlink()
            else:
                path.write_text(what if isinstance(what, str) else json.dumps(what))
        git("add", "-A", cwd=self.seed)
        git("commit", "-qm", "plan", cwd=self.seed)
        git("push", "-q", "origin", "main", cwd=self.seed)

    def path(self, slice_id):
        spec, part = slice_id.split("-")
        return f"docs/specs/{spec}-x/slice-{part}-y.md"

    def act(self, code):
        (self.bin / "act.py").write_text(code)

    def version(self, text, code=0):
        """What `claude --version` prints, and its exit code."""
        (self.bin / "version.json").write_text(json.dumps([text, code]))

    def start(self, *args, cwd=None, **env):
        return subprocess.Popen([sys.executable, "-c", QUICK, *args], cwd=cwd or self.work, text=True,
                                env={**self.env, **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def run(self, *args, code=0, **more):
        process = self.start(*(args or ["run"]), **more)
        out = process.communicate(timeout=120)[0]
        assert process.returncode == code, out
        assert "Traceback" not in out, out
        return out

    @property
    def claims(self):
        return git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads/hopper", cwd=self.bare).split()

    def tip(self, ref="main"):
        return git("rev-parse", ref, cwd=self.bare)

    def setting(self, **more):
        self.plan({"hopper.json": {**HOPPER, **more}})

    def servo(self, code):
        (self.bin / "servo.py").write_text(code)

    def gh(self, code):
        (self.bin / "gh.py").write_text(code)

    def others(self, code):
        """What GitHub says of the checks beside servo's: `answer.append(check("test", "FAILURE"))`, say."""
        (self.bin / "others.py").write_text(code)

    def events(self, *what):
        return [e for e in self.log if e["what"] in what]

    def lines(self, name="calls.jsonl"):
        path = self.bin / name
        return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

    @property
    def log_path(self):
        return self.work / ".git/hopper/log.jsonl"

    @property
    def log(self):
        return [json.loads(x) for x in self.log_path.read_text().splitlines()] if self.log_path.exists() else []

    @property
    def github(self):
        path = self.bin / "github.json"
        return json.loads(path.read_text()) if path.exists() else {"calls": [], "pulls": []}


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


@pytest.fixture
def ready(world):
    """One slice, and a review in servo.json."""
    world.plan({"001-01": a_slice(title="A discount"), "servo.json": {**SERVO, "review": REVIEW}})
    return world


@pytest.fixture
def inside(world, monkeypatch):
    """This process works in the owner's checkout, without the settings of whoever runs the tests."""
    monkeypatch.chdir(world.work)
    for name, value in world.env.items():
        monkeypatch.setenv(name, value)
