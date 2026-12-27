"""`--repo` on each command, called from elsewhere."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
GIT = shutil.which("git")
JIG = r'''
"""jig status --json, for the project that it is called in."""
import json, subprocess, sys
from pathlib import Path
home = Path(__file__).resolve().parent.parent
top = subprocess.run(["GIT", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
known = json.loads((home / "slices.json").read_text())
if sys.argv[1:] != ["status", "--json"] or top not in known:
    print("jig: no project here", file=sys.stderr); sys.exit(2)
print(json.dumps({"version": 1, "specs": [{"id": "001-x", "path": "docs/specs/001-x/spec.md", "status": "ready", "release": None,
    "slices": [{"id": i, "path": f"docs/specs/001-x/slice-{i}.md", "status": s, "repos": None, "spec_trailer": False,
                "review": None} for i, s in known[top]]}]}))
'''
SERVO = r'''
"""servo's ready.py: launch, spend record and spend status."""
import json, shlex, sys
from pathlib import Path
home, args = Path(__file__).resolve().parent.parent, sys.argv[1:]
opt = lambda name: args[args.index(name) + 1] if name in args else None
with open(home / "servo-calls", "a") as f:
    f.write(json.dumps(args) + "\n")
if args[0] == "launch":
    cap = ["--max-budget-usd", opt("--budget-usd")] if opt("--host") == "claude" else ["--max-ai-credits", opt("--credits")]
    print(shlex.join(["env", "PEGBOARD_UNATTENDED=1", "PEGBOARD_RUN_ID=run-" + opt("--goal"), opt("--host"), "-p", "build it", *cap]))
elif args[:2] == ["spend", "status"]:
    print((home / "ends.json").read_text())
elif args[:2] == ["spend", "record"]:
    print("ready: recorded")
else:
    sys.exit(2)
'''
WORKER = r'''
"""claude or copilot: notes its environment and folder, and does what worker.sh says."""
import json, os, subprocess, sys
from pathlib import Path
home = Path(__file__).resolve().parent.parent
if sys.argv[1:3] == ["plugin", "list"]:
    print("[]"); sys.exit(0)
with open(home / "worker-calls", "a") as f:
    f.write(json.dumps({"env": dict(os.environ), "cwd": os.getcwd()}) + "\n")
who = {f"GIT_{a}_{b}": "w@example.com" for a in ("AUTHOR", "COMMITTER") for b in ("NAME", "EMAIL")}
sys.exit(subprocess.run(["sh", "-e", str(home / "worker.sh")], env={**os.environ, **who}).returncode)
'''
GH = r'''
"""gh: `pr list`, `pr view`, `pr create`, `repo view` and the REST calls for pull requests."""
import json, re, subprocess, sys
from pathlib import Path
home, args = Path(__file__).resolve().parent.parent, sys.argv[1:]
state = json.loads((home / "gh.json").read_text())
SHORT = {"-t": "--title", "-b": "--body", "-F": "--body-file", "-B": "--base", "-H": "--head", "-d": "--draft", "-q": "--jq",
         "-R": "--repo", "-s": "--state", "-L": "--limit", "-l": "--label", "-X": "--method"}
FLAGS = ("--draft", "--fill", "--fill-first", "--paginate", "--silent", "--web", "--auto", "--undo", "--squash", "--merge", "--rebase")
opts, plain, fields, rest = {}, [], {}, list(args)
while rest:
    word = rest.pop(0)
    if args[0] == "api" and word in ("-f", "-F", "--field", "--raw-field"):
        key, _, value = rest.pop(0).partition("="); fields[key] = value; continue
    name, eq, value = word.partition("=") if word.startswith("--") else (SHORT.get(word, word), "", "")
    if not name.startswith("-"): plain.append(word)
    elif name in FLAGS: opts[name] = value or "true"
    else: opts[name] = value if eq else rest.pop(0)

def log(what, **more):
    with open(home / "gh-calls", "a") as f:
        f.write(json.dumps({"what": what, **more}) + "\n")

def show(data):
    want = opts.get("--jq")
    if want is None: print(json.dumps(data)); return
    many = data if isinstance(data, list) else [data]
    key = next((k for k in ("html_url", "url", "number", "defaultBranchRef", "default_branch") if k in want), None)
    if "length" in want: print(len(many))
    elif key == "defaultBranchRef": print("main")
    elif key: print("\n".join(str(x.get(key, "")) for x in many))
    else: print(json.dumps(data))

def pulls(head):
    head = head.split(":")[-1]
    ours = {"name": "calc", "full_name": "acme/calc", "fork": False, "owner": {"login": "acme"}}  # the fields of both `--json` and the REST API
    return [dict(number=int(u.rsplit("/", 1)[1]), url=u, html_url=u, state="OPEN", isDraft=True, draft=True, headRefName=h, baseRefName="main",
                 isCrossRepository=False, headRepository={"name": "calc", "nameWithOwner": "acme/calc"}, headRepositoryOwner={"login": "acme"},
                 closed=False, closedAt=None, mergedAt=None, merged_at=None, labels=[], author={"login": "acme"}, user={"login": "acme"}, body="",
                 createdAt="2026-01-01T00:00:00Z", updatedAt="2026-01-01T00:00:00Z", created_at="2026-01-01T00:00:00Z", updated_at="2026-01-01T00:00:00Z",
                 head={"ref": h, "label": f"acme:{h}", "repo": ours, "user": {"login": "acme"}}, base={"ref": "main", "label": "acme:main", "repo": ours},
                 title="x") for h, u in state.get("open", {}).items() if head in ("", h)]

def create(title, body, head, base, draft):
    if state.get("create_fails"): print("pull request create failed: refused", file=sys.stderr); sys.exit(1)
    head = head or subprocess.run(["GIT", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    if pulls(head):
        print(f'a pull request for branch "{head}" into branch "main" already exists:\n{pulls(head)[0]["url"]}', file=sys.stderr); sys.exit(1)
    log("create", title=title, body=body, head=head.split(":")[-1], base=base or "main", draft=draft == "true")
    return "https://github.com/acme/calc/pull/7"

if state.get("down"): print("gh: not logged in", file=sys.stderr); sys.exit(4)
if plain[:2] == ["pr", "create"]:
    file = opts.get("--body-file")
    body = opts.get("--body") or (sys.stdin.read() if file == "-" else Path(file).read_text() if file else "")
    title = opts.get("--title")
    if title is None and "--fill-first" in opts:
        asked = ["GIT", "log", "--reverse", "--format=%s", f"origin/{opts.get('--base', 'main')}..{opts.get('--head', 'HEAD')}"]
        title = subprocess.run(asked, capture_output=True, text=True).stdout.split("\n")[0]
    print(create(title, body, opts.get("--head"), opts.get("--base"), opts.get("--draft", "false")))
elif plain[:2] == ["pr", "list"]:
    show([] if opts.get("--state") in ("closed", "merged") else pulls(opts.get("--head", "")))
elif plain[:2] == ["pr", "view"]:
    found = pulls(plain[2] if len(plain) > 2 else "")
    if not found: print("no pull requests found for branch", file=sys.stderr); sys.exit(1)
    show(found[0])
elif plain[:2] == ["repo", "view"]:
    show({"defaultBranchRef": {"name": "main"}, "nameWithOwner": "acme/calc", "url": "https://github.com/acme/calc"})
elif plain[:2] == ["auth", "status"]:
    pass
elif plain[0] == "api" and re.search(r"/pulls(\?|$)", plain[1]):
    if opts.get("--method", "POST" if "title" in fields or "--input" in opts else "GET") == "POST":
        if "--input" in opts: fields = json.loads(sys.stdin.read() if opts["--input"] == "-" else Path(opts["--input"]).read_text())
        url = create(fields.get("title"), fields.get("body", ""), fields.get("head"), fields.get("base"), str(fields.get("draft", "false")).lower())
        show({"html_url": url, "url": url, "number": 7})
    else:
        asked = re.search(r"head=([^&]+)", plain[1])
        show(pulls((asked[1] if asked else fields.get("head", "")).replace("%2F", "/").replace("%3A", ":")))
elif plain[0] == "api":
    show({"default_branch": "main"})
else:
    log("other", args=args); print("gh: not here", file=sys.stderr); sys.exit(1)
'''


def git(folder, *args):
    who = {f"GIT_{a}_{b}": "t@example.com" for a in ("AUTHOR", "COMMITTER") for b in ("NAME", "EMAIL")}
    return subprocess.run([GIT, *args], cwd=folder, check=True, capture_output=True, text=True,
                          env={**os.environ, **who}).stdout.strip()


class World:
    """A clone of a project on a remote, with stand-ins for jig, servo, the agents and gh."""

    def __init__(self, tmp):
        self.tmp, self.bare, self.seed = tmp, tmp / "remote.git", tmp / "seed"
        self.work, self.fakes = tmp / "work", tmp / "fakes"
        (self.fakes / "bin").mkdir(parents=True)
        (tmp / "home").mkdir()
        for name, text in {"jig": JIG, "ready.py": SERVO, "claude": WORKER, "copilot": WORKER, "gh": GH}.items():
            path = self.fakes / "bin" / name
            path.write_text(f"#!{sys.executable}\n" + text.replace('"GIT"', repr(GIT)))
            path.chmod(0o755)
        git(tmp, "init", "-q", "--bare", "-b", "main", str(self.bare))
        git(tmp, "clone", "-q", str(self.bare), str(self.seed))
        git(self.seed, "checkout", "-q", "-B", "main")
        self.commit("chore: first")
        git(self.seed, "push", "-q", "origin", "main")
        git(tmp, "clone", "-q", str(self.bare), str(self.work))
        ssh = self.fakes / "ssh"  # the address is one of GitHub's, for those who read owner and name from it; nothing leaves this computer
        ssh.write_text(f"""#!/bin/sh\nfor last; do :; done\nverb=${{last#git-}}\nexec '{GIT}' "${{verb%% *}}" '{self.bare}'\n""")
        ssh.chmod(0o755)
        for key, value in {"remote.origin.url": "git@github.com:acme/calc.git", "core.sshCommand": str(ssh), "ssh.variant": "simple"}.items():
            git(self.work, "config", key, value)
        self.slices(("001-01", "ready"))
        self.worker("true")
        self.ends({"run-001-01": "pass"})
        self.gh()
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith(("HOPPER", "GIT_CONFIG"))},
                    "HOME": str(tmp / "home"), "PYTHONPATH": str(ROOT), "PATH": f"{self.fakes / 'bin'}:{os.environ['PATH']}",
                    "GIT_TERMINAL_PROMPT": "0"}

    def commit(self, message):
        git(self.seed, "commit", "-q", "--allow-empty", "-m", message)

    def slices(self, *some, folder=None):
        path = self.fakes / "slices.json"
        known = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**known, str((folder or self.work).resolve()): some}))

    def worker(self, script):
        (self.fakes / "worker.sh").write_text(script + "\n")

    def ends(self, runs):
        (self.fakes / "ends.json").write_text(json.dumps({"runs": [
            {"run_id": k, "goal": k[4:], "reserved": 5.0, "settled": None, "end": v} for k, v in runs.items()]}))

    def gh(self, **state):
        (self.fakes / "gh.json").write_text(json.dumps(state))

    def lines(self, name):
        path = self.fakes / name
        return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

    def hopper(self, *args, cwd=None, **env):
        return subprocess.run([sys.executable, "-m", "hopper", *args], cwd=cwd or self.work, env={**self.env, **env},
                              capture_output=True, text=True, timeout=60)

    def run(self, host="claude", *more, **env):
        cap = ("--budget-usd", "5") if host == "claude" else ("--credits", "40")
        return self.hopper("run", "--once", "--host", host, *cap, *more, **env)

    def remote(self, branch):
        return git(self.bare, "for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}")

    def record(self):
        return json.loads((self.work / ".hopper/passes.jsonl").read_text().splitlines()[-1])


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


@pytest.fixture
def away(world):
    """A folder beside the project that has nothing to do with it."""
    (world.tmp / "away").mkdir()
    world.away = world.tmp / "away"
    world.git_env = {"GIT_CEILING_DIRECTORIES": str(world.tmp)}
    return world


def there(world, command, *args, repo=None, cwd=None):
    r = world.hopper(command, *args, "--repo", str(repo or world.work), cwd=cwd or world.away, **world.git_env)
    assert "Traceback" not in r.stderr, r
    return r


def test_next(away):
    r = there(away, "next")
    assert r.returncode == 0 and r.stdout.split()[0] == "001-01", r


def test_a_relative_folder_and_one_below_the_top(away):
    (away.work / "src").mkdir()
    for repo in ("../work", "../work/src"):
        r = there(away, "next", repo=repo)
        assert r.returncode == 0 and r.stdout.split()[0] == "001-01", r


def test_claim_and_release(away):
    r = there(away, "claim", "001-01")
    assert r.returncode == 0 and away.remote("hopper/001-01") == away.remote("main"), r
    r = there(away, "release", "001-01")
    assert r.returncode == 0 and not away.remote("hopper/001-01"), r


def test_claims_are_the_same_as_from_inside(away):
    git(away.seed, "push", "-q", "origin", "main:refs/heads/hopper/001-01", "main:refs/heads/hopper/001-02")
    away.gh(open={"hopper/001-02": "https://github.com/acme/calc/pull/7"})
    inside, r = away.hopper("claims"), there(away, "claims")
    assert inside.returncode == r.returncode == 0, r
    assert r.stdout == inside.stdout and "pull/7" in r.stdout and "slice ready" in r.stdout


def test_run_works_and_keeps_its_log_in_the_project(away):
    away.worker('echo a > work.txt; git add work.txt; git commit -qm "feat: the work"')
    r = there(away, "run", "--once", "--host", "claude", "--budget-usd", "5", repo="../work")
    assert r.returncode == 0, r
    assert away.record()["pr"] == "https://github.com/acme/calc/pull/7"
    [call] = away.lines("worker-calls")
    assert Path(call["cwd"]).resolve() == (away.work / ".hopper/worktrees/001-01").resolve()
    assert not list(away.away.iterdir())


def test_the_named_project_counts_not_the_one_around_you(away):
    other = away.tmp / "other"
    git(away.tmp, "clone", "-q", str(away.bare), str(other))
    away.slices(("009-09", "ready"), folder=other)
    git(other, "remote", "set-url", "origin", str(away.tmp / "gone.git"))
    r = there(away, "next", cwd=other)
    assert r.returncode == 0 and r.stdout.split()[0] == "001-01", r
    r = there(away, "claims", cwd=other)
    assert r.returncode == 0, r


@pytest.mark.parametrize("command", [("next",), ("claim", "001-01"), ("claims",), ("release", "001-01"),
                                     ("run", "--once", "--host", "claude", "--budget-usd", "5")])
def test_a_wrong_folder(away, command):
    for repo in (away.tmp / "missing", away.away):
        r = there(away, *command, repo=repo, cwd=away.work)
        assert r.returncode == 2 and r.stderr.strip(), r
    assert not away.remote("hopper/001-01")


def test_without_the_option_nothing_changes(away):
    r = away.hopper("next")
    assert r.returncode == 0 and r.stdout.split()[0] == "001-01", r
    assert away.hopper("next", cwd=away.away, **away.git_env).returncode == 2
