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
    # A worker sees only named variables (B-worker-env): let a fake one commit as `t`,
    # without the developer's own git setup, as a CI runner with no identity needs.
    e["HOPPER_PASS_ENV"] = " ".join(GIT_ENV)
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
    """A fake jig: `status --json` prints what set() wrote; anything else exits 9. In a
    claim worktree it prints what set_worktree() wrote, if anything: the claim branch's
    own slice files, which a worker may have changed."""
    out = tmp_path / "jig-out"
    out_wt = tmp_path / "jig-out-worktree"
    script = tmp_path / "fakejig.py"
    script.write_text(
        "import os, sys\n"
        f"OUT, WT = {str(out)!r}, {str(out_wt)!r}\n"
        "if '/.hopper/worktrees/' in os.getcwd() and os.path.exists(WT):\n"
        "    OUT = WT\n"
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

        def set_worktree(self, data):
            out_wt.write_text(data if isinstance(data, str) else json.dumps(data))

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
    book[run_id] = {"goal": goal, "reserved": float(cap), "settled": None,
                    "end": rule.get("end", "pass")}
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
    if config.get("status_raw") is not None:  # a broken status, verbatim
        print(config["status_raw"])
        sys.exit(config.get("status_exit", 0))
    spent = sum(r["reserved"] if r["settled"] is None else r["settled"]
                for r in book.values())
    # The real v1 shape (ready.py cmd_spend): runs is a list of objects.
    print(json.dumps({"ledger": str(ledger), "ceiling": {},
                      "spent": {"usd": spent, "credits": 0},
                      "remaining": {"usd": None, "credits": None}, "unknown_runs": 0,
                      "runs": [{"run_id": k, "goal": r["goal"], "reserved": r["reserved"],
                                "settled": r["settled"], "end": r.get("end")}
                               for k, r in book.items()]}, indent=2))
else:
    refuse("unexpected", " ".join(args))
'''

FAKE_HOST = r'''#!PYTHON
"""Fake host CLI: logs its argv, cwd, branch, PEGBOARD_* env and the names of every other
variable (never their values), makes a commit if asked, then exits HOST_EXIT."""
import json, os, subprocess, sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
NAME = Path(sys.argv[0]).name
if sys.argv[1:3] == ["plugin", "list"]:  # slice 001-05: what plugins.json scripts
    with open(HOME / "plugins.jsonl", "a") as log:
        log.write(json.dumps({"host": NAME, "argv": sys.argv[1:], "cwd": os.getcwd(),
                              "names": sorted(os.environ)}) + "\n")
    path = HOME / f"plugins-{NAME}.json"
    plan = json.loads(path.read_text()) if path.exists() else {"entries": []}
    if plan.get("sleep"):
        __import__("time").sleep(plan["sleep"])
    sys.stdout.write(plan["raw"] if "raw" in plan else json.dumps(plan["entries"]))
    sys.exit(plan.get("exit", 0))
branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                        capture_output=True, text=True).stdout.strip()
with open(HOME / "host.jsonl", "a") as log:
    log.write(json.dumps({"argv": [Path(sys.argv[0]).name] + sys.argv[1:],
                          "cwd": os.getcwd(), "branch": branch,
                          "env": {k: v for k, v in os.environ.items()
                                  if k.startswith("PEGBOARD_")},
                          "names": sorted(os.environ)}) + "\n")
actions = HOME / "host-actions.json"
for act in (json.loads(actions.read_text()) if actions.exists() else []):
    if act == "commit":
        Path("work.txt").write_text("built\n")
        subprocess.run(["git", "add", "work.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "feat(calc): the work"], check=True)
    elif act == "untracked":
        Path("stray.txt").write_text("x\n")
    elif act == "modified":
        Path("work.txt").write_text("changed\n")
    elif act == "detach":
        subprocess.run(["git", "checkout", "-q", "--detach"], check=True)
    elif act == "sleep":
        import time
        time.sleep(60)
    elif act == "pause":
        import time
        time.sleep(2.2)
    elif isinstance(act, list):
        subprocess.run(act, check=True)
code = HOME / "host-exit"
sys.exit(int(code.read_text()) if code.exists() else 0)
'''

FAKE_GH = r'''#!PYTHON
"""Fake gh, as a Claude Code cloud session serves it: `gh pr ...` (GraphQL) is refused,
and `gh api` reaches the REST pulls endpoint, scripted by gh.json. Every call is logged."""
import json, sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
path = HOME / "gh.json"
config = json.loads(path.read_text()) if path.exists() else {}
args = sys.argv[1:]
with open(HOME / "gh.jsonl", "a") as log:
    log.write(json.dumps(args) + "\n")
if args[:1] == ["pr"]:
    print("HTTP 403: GitHub GraphQL is not available from Claude Code sessions; "
          "use the REST API", file=sys.stderr)
    sys.exit(1)
if args[:1] != ["api"] or not any("/pulls" in a for a in args):
    print("unexpected gh call", file=sys.stderr); sys.exit(9)
if "POST" in args:
    if config.get("create_fail"):
        print(config["create_fail"], file=sys.stderr); sys.exit(1)
    print("https://github.com/acme/calc/pull/7")
else:
    if config.get("list_fail"):
        print("gh: not logged in", file=sys.stderr); sys.exit(4)
    query = next((a for a in args if "head=" in a), "")
    head = query.split("head=", 1)[1].split("&")[0].split(":", 1)[-1] if query else ""
    by_head = config.get("open_by_head")
    print("\n".join(by_head.get(head, []) if by_head is not None else config.get("open", [])))
'''


@pytest.fixture
def servo(tmp_path):
    """Fake `ready.py`, `claude` and `copilot` on a bin dir; read back what they saw."""
    home = tmp_path / "fakes"
    bindir = home / "bin"
    bindir.mkdir(parents=True)
    for name, body in (("ready.py", FAKE_SERVO), ("claude", FAKE_HOST),
                       ("copilot", FAKE_HOST),
                       ("codex", FAKE_HOST), ("gh", FAKE_GH)):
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

        def plugins(self, host, entries=(), **plan):
            """What `<host> plugin list --json` prints: entries, or raw text; exit, sleep."""
            (home / f"plugins-{host}.json").write_text(json.dumps({"entries": list(entries),
                                                                    **plan}))

        def plugin_calls(self):
            path = home / "plugins.jsonl"
            return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

        def host_actions(self, *actions):
            (home / "host-actions.json").write_text(json.dumps(list(actions)))

        def gh(self, **config):
            (home / "gh.json").write_text(json.dumps(config))

        def status(self, raw, code=0):
            data = json.loads((home / "servo.json").read_text())
            data.update(status_raw=raw, status_exit=code)
            (home / "servo.json").write_text(json.dumps(data))

        def gh_calls(self):
            path = home / "gh.jsonl"
            return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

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


@pytest.fixture
def world(repo, jig, servo):
    """A clone with a remote, a fake jig, and fake servo and hosts on PATH."""
    class World:
        pass

    w = World()
    w.repo, w.jig, w.servo = repo, jig, servo
    w.ready = lambda *ids: jig.set(jig_status(*[(i, "ready") for i in ids]))
    return w


PR = "https://github.com/acme/calc/pull/12"


@pytest.fixture
def claimed(repo, jig, servo):
    """001-01 empty, 001-02 with two commits of work, 001-03 with an open PR."""
    git("push", "-q", "origin", "main:refs/heads/hopper/001-01", cwd=repo.seed)
    git("checkout", "-q", "-b", "w2", "main", cwd=repo.seed)
    commit(repo.seed, "w2a")
    commit(repo.seed, "w2b")
    git("push", "-q", "origin", "w2:refs/heads/hopper/001-02", cwd=repo.seed)
    git("checkout", "-q", "-b", "w3", "main", cwd=repo.seed)
    commit(repo.seed, "w3a")
    git("push", "-q", "origin", "w3:refs/heads/hopper/001-03", cwd=repo.seed)
    git("checkout", "-q", "main", cwd=repo.seed)
    servo.gh(open_by_head={"hopper/001-03": [PR]})
    jig.set(jig_status(("001-01", "ready"), ("001-02", "ready"), ("001-03", "done")))
    return repo
