import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}


def env(path_prefix=None):
    e = dict(os.environ, **GIT_ENV)
    e["PYTHONPATH"] = str(ROOT) + os.pathsep + e.get("PYTHONPATH", "")
    if path_prefix:
        e["PATH"] = str(path_prefix) + os.pathsep + e["PATH"]
    return e


def git(*args, cwd):
    out = subprocess.run(["git", *args], cwd=cwd, env=env(), check=True,
                         capture_output=True, text=True)
    return out.stdout.strip()


def hopper(*args, cwd, path_prefix=None, env_extra=None, keep_hopper_jig=True):
    e = env(path_prefix)
    if not keep_hopper_jig:
        e.pop("HOPPER_JIG", None)
    e.update(env_extra or {})
    return subprocess.run([sys.executable, "-m", "hopper", *args], cwd=cwd,
                          env=e, capture_output=True, text=True, timeout=60)


def start_hopper(*args, cwd):
    return subprocess.Popen([sys.executable, "-m", "hopper", *args], cwd=cwd, env=env(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def remote_ref(bare, ref):
    """The SHA of ref on the bare remote, or None if it does not exist."""
    out = git("for-each-ref", "--format=%(objectname)", ref, cwd=bare)
    return out or None


def remote_refs(bare):
    return git("for-each-ref", "--format=%(refname) %(objectname)", cwd=bare)


def commit(clone, name):
    (Path(clone) / name).write_text(name)
    git("add", name, cwd=clone)
    git("commit", "-qm", name, cwd=clone)
    return git("rev-parse", "HEAD", cwd=clone)


@pytest.fixture
def repo(tmp_path):
    """A bare remote whose default branch is main, and a clone of it (`work`)."""
    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=tmp_path)
    seed = tmp_path / "seed"
    git("clone", "-q", str(bare), str(seed), cwd=tmp_path)
    git("checkout", "-q", "-b", "main", cwd=seed)
    commit(seed, "a")
    git("push", "-q", "origin", "main", cwd=seed)
    work = tmp_path / "work"
    git("clone", "-q", str(bare), str(work), cwd=tmp_path)

    class Repo:
        pass

    r = Repo()
    r.tmp, r.bare, r.seed, r.work = tmp_path, bare, seed, work
    r.tip = lambda: remote_ref(bare, "refs/heads/main")
    return r


def jig_status(*slices):
    """`jig status --json` output (the v3.0.0-beta.12 shape) for (id, status) pairs."""
    return {"version": 1, "specs": [{
        "id": "001-x", "path": "docs/specs/001-x/spec.md", "status": "ready",
        "release": None,
        "slices": [{"id": i, "path": f"docs/specs/001-x/slice-{i}.md", "status": s,
                    "repos": None, "spec_trailer": False, "review": None}
                   for i, s in slices]}]}


@pytest.fixture
def jig(tmp_path):
    """A fake jig: `status --json` prints what set() wrote; anything else exits 9."""
    out = tmp_path / "jig-out"
    script = tmp_path / "fakejig.py"
    script.write_text(
        "import sys\n"
        f"OUT = {str(out)!r}\n"
        "if sys.argv[1:] != ['status', '--json']:\n"
        "    sys.exit(9)\n"
        "data = open(OUT).read()\n"
        "if data.startswith('EXIT:'):\n"
        "    sys.stderr.write('jig: broken\\n'); sys.exit(int(data[5:]))\n"
        "sys.stdout.write(data)\n")

    class Jig:
        cmd = f"{sys.executable} {script}"

        def set(self, data):
            out.write_text(data if isinstance(data, str) else json.dumps(data))

    return Jig()


FAKE_SERVO = r'''#!PYTHON
"""Fake servo ready.py: the v1.0.0-beta.3 launch and spend surface, scripted by a JSON
config. Every call is logged to calls.jsonl."""
import json, shlex, sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
config = json.loads((HOME / "servo.json").read_text())
args = sys.argv[1:]
with open(HOME / "calls.jsonl", "a") as log:
    log.write(json.dumps(args) + "\n")
ledger = HOME / "ledger.json"
book = json.loads(ledger.read_text()) if ledger.exists() else {}


def opt(name):
    return args[args.index(name) + 1] if name in args else None


def refuse(code, msg):
    print(f"ready: refused ({code}): {msg}", file=sys.stderr)
    sys.exit(2)


if args[0] == "launch":
    goal, host = opt("--goal"), opt("--host")
    if host == "codex" and "--allow-codex" not in args:
        refuse("codex_refused", "unattended Codex has no native spend cap; "
                                "pass --allow-codex only for an attended run")
    rule = config.get(goal, {})
    if "refuse" in rule:
        refuse(rule["refuse"], f"{goal} refused for testing")
    for cmd in rule.get("before", []):
        __import__("subprocess").run(cmd, check=True)
    run_id = f"run{goal.replace('-', '')}"
    cap = opt("--budget-usd") or opt("--credits")
    book[run_id] = {"goal": goal, "reserved": float(cap), "settled": None}
    ledger.write_text(json.dumps(book))
    objective = rule.get("objective", f"objective {goal}")
    if host == "claude":
        cmd = [host, "-p", objective, "--max-budget-usd", cap]
    else:
        cmd = [host, "-p", objective, "--max-ai-credits", cap]
    prefix = [] if rule.get("no_prefix") else [
        "env", "PEGBOARD_UNATTENDED=1", f"PEGBOARD_RUN_ID={run_id}"]
    print(rule.get("raw") or " ".join(shlex.quote(p) for p in prefix + cmd))
elif args[:2] == ["spend", "record"]:
    run_id = opt("--run")
    if run_id not in book:
        refuse("unknown_run", f"no launched run {run_id!r}")
    book[run_id]["settled"] = float(opt("--usd") or opt("--credits"))
    ledger.write_text(json.dumps(book))
    print(f"ready: recorded spend for run {run_id}")
elif args[:2] == ["spend", "status"]:
    spent = sum(r["reserved"] if r["settled"] is None else r["settled"]
                for r in book.values())
    print(json.dumps({"spent": spent, "runs": book}))
else:
    refuse("unexpected", " ".join(args))
'''

FAKE_HOST = r'''#!PYTHON
"""Fake host CLI: logs its argv, cwd, branch, PEGBOARD_* env and the names of every other
variable (never their values), makes a commit if asked, then exits HOST_EXIT."""
import json, os, subprocess, sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                        capture_output=True, text=True).stdout.strip()
with open(HOME / "host.jsonl", "a") as log:
    log.write(json.dumps({"argv": [Path(sys.argv[0]).name] + sys.argv[1:],
                          "cwd": os.getcwd(), "branch": branch,
                          "env": {k: v for k, v in os.environ.items()
                                  if k.startswith("PEGBOARD_")},
                          "names": sorted(os.environ)}) + "\n")
if (HOME / "host-commit").exists():
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "work"], check=True)
code = HOME / "host-exit"
sys.exit(int(code.read_text()) if code.exists() else 0)
'''


@pytest.fixture
def servo(tmp_path):
    """Fake `ready.py`, `claude` and `copilot` on a bin dir; read back what they saw."""
    home = tmp_path / "fakes"
    bindir = home / "bin"
    bindir.mkdir(parents=True)
    for name, body in (("ready.py", FAKE_SERVO), ("claude", FAKE_HOST),
                       ("copilot", FAKE_HOST)):
        path = bindir / name
        path.write_text(body.replace("#!PYTHON", "#!" + sys.executable, 1))
        path.chmod(0o755)
    (home / "servo.json").write_text("{}")

    class Servo:
        bin = bindir

        def configure(self, **rules):
            (home / "servo.json").write_text(json.dumps(rules))

        def host_exit(self, code):
            (home / "host-exit").write_text(str(code))

        def host_commits(self):
            (home / "host-commit").touch()

        def calls(self):
            path = home / "calls.jsonl"
            return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

        def hosts(self):
            path = home / "host.jsonl"
            return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

        def ledger(self):
            path = home / "ledger.json"
            return json.loads(path.read_text()) if path.exists() else {}

    return Servo()
