"""A project on a stand-in for GitHub, and stand-ins for the programs that hopper calls. No login, no network."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODEL = "claude-haiku-4-5"
HOPPER = {"model": MODEL, "max_usd": 2.0, "max_usd_per_day": 10.0}
SERVO = {"checks": {"unit": "true"}, "run_tests": "true {report} {files}", "owner_files": ["servo.json", "acceptance/**"],
         "docs": ["docs/**"], "tests": ["tests/**"], "workers": ["hopper/**"]}
GIT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}

# Runs act.py beside it, which plays the worker: `cost`, `subtype` and `code` may be set, or `build()` called.
CLAUDE = '''
import json, os, pathlib, re, subprocess, sys, time
here = pathlib.Path(__file__).resolve().parent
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
    write("code.py", "x = 1\\n")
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

# Keeps pull requests in github.json beside it.
GH = '''
import json, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
if (here / "gh-broken").exists():
    sys.exit("gh: To get started with GitHub CLI, please run:  gh auth login")
state = here / "github.json"
data = json.loads(state.read_text()) if state.exists() else {"calls": [], "pulls": []}
args = sys.argv[1:]
assert args.pop(0) == "api", args
method = args[args.index("-X") + 1] if "-X" in args else "GET"
path = next(a for a in args if a.startswith("repos/"))
sent = json.loads(sys.stdin.read()) if "--input" in args else None
data["calls"].append([method, path, sent])
parts = path.split("?")[0].split("/")[3:]
answer = {}
if not parts:
    answer = {"permissions": {"push": True}}
elif parts == ["pulls"] and method == "GET":
    head = path.split("head=")[1].split("&")[0].split(":")[1]
    answer = [p for p in data["pulls"] if p["head"] == head]
elif parts == ["pulls"]:
    n = len(data["pulls"]) + 1
    answer = {**sent, "number": n, "html_url": f"https://github.example/pull/{n}", "labels": []}
    data["pulls"].append(answer)
elif parts[0] == "pulls":
    answer = data["pulls"][int(parts[1]) - 1]
    answer.update(sent)
elif parts[0] == "issues" and parts[2] == "labels":
    data["pulls"][int(parts[1]) - 1]["labels"] += sent["labels"]
else:
    sys.exit(f"gh: not known here: {args}")
state.write_text(json.dumps(data))
print(json.dumps(answer))
'''

# As `servo check --static` answers when nothing is wrong. servo.py beside it may change `answer` and `code`.
SERVO_STAND_IN = '''
import json, pathlib, re, subprocess, sys
here = pathlib.Path(__file__).resolve().parent
args = sys.argv[1:]
assert args[:3] == ["check", "--static", "--json"], args
given = dict(zip(args[3::2], args[4::2]))
with (here / "servo-calls.jsonl").open("a") as f:
    f.write(json.dumps(given) + "\\n")
def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout
changed = git("diff", "--name-only", given["--base"], given["--head"]).split()
done = [re.sub(r".*/(\\d+)-.*/slice-(\\d+)-.*", r"\\1-\\2", p) for p in changed
        if "/slice-" in p and "status: done" in git("show", given["--head"] + ":" + p)]
stopped = [p for p in changed if "/decisions/" in p]
answer = {"verdict": "pass", "static": True, "claims": {"slices": done, "fix": False}, "reasons": [], "not_checked": [],
          "stopped": "0007" if stopped and stopped == changed else None}
code = 3
extra = here / "servo.py"
if extra.exists():
    exec(extra.read_text())
print(answer if isinstance(answer, str) else json.dumps(answer))
sys.exit(code)
'''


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
        self.act("build()")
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

    def start(self, *args, cwd=None, **env):
        return subprocess.Popen([sys.executable, "-m", "hopper", *args], cwd=cwd or self.work, text=True,
                                env={**self.env, **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def run(self, *args, code=0, **more):
        process = self.start(*(args or ["run"]), **more)
        out = process.communicate(timeout=60)[0]
        assert process.returncode == code, out
        assert "Traceback" not in out, out
        return out

    @property
    def claims(self):
        return git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads/hopper", cwd=self.bare).split()

    def tip(self, ref="main"):
        return git("rev-parse", ref, cwd=self.bare)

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
def inside(world, monkeypatch):
    """This process works in the owner's checkout, without the settings of whoever runs the tests."""
    monkeypatch.chdir(world.work)
    for name, value in world.env.items():
        monkeypatch.setenv(name, value)
