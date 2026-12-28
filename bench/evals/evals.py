#!/usr/bin/env python3
"""The evals of the factory: small invented tasks, and real past work of its own repositories. See README.md.

    python3 bench/evals/evals.py --fetch                             once: clones the sources to ~/.cache/hopper-evals
    python3 bench/evals/evals.py --prove [--tasks r01,x01]           free: the hidden tests against a right and a hasty solution
    python3 bench/evals/evals.py --dry [--tasks …]                   free: a stand-in in the place of the model, everything else is real
    PARTS_MODEL=... python3 bench/evals/evals.py --label mid --stage pilot --tasks r01 --budget 10      paid; the budget is for all calls together
    PARTS_MODEL=... python3 bench/evals/evals.py --label mid --stage count --budget 60                  paid

Walls, sessions and grading are those of bench/parts and bench/slim, which aren't changed.
"""

import argparse
import concurrent.futures
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "slim"), str(HERE.parent / "parts")]
import grade  # noqa: E402
import slim  # noqa: E402
from github import closed_in  # noqa: E402

base = slim.base
CONFIG = json.loads((HERE / "config.json").read_text())
base.CONFIG["minutes"] = CONFIG["minutes"]  # some of these projects have slow tests, and the dollars are capped anyway
RESULTS = HERE / os.environ.get("EVALS_RESULTS", CONFIG["results"])  # a folder for each text of jig that is counted
SOURCES = Path(os.environ.get("EVALS_SOURCES", Path.home() / ".cache/hopper-evals"))
SETUPS = {"N": "no harness: the project with its recorded decisions", "P": "jig as proposed"}
YES = "Yes, replace it."
ALWAYS_GONE = [".claude", ".codex", ".codex-plugin", ".claude-plugin", ".agents", ".github", ".jig", ".servo", "CLAUDE.md", "AGENTS.md", "CHANGELOG.md", "CONTRIBUTING.md",
               "hosts", *(f"docs/{x}" for x in ("specs", "bugs", "releases", "runs", "research", "memory", "lean"))]
JUNK = re.compile(r"(^|/)(__pycache__|\.pytest_cache|\.ruff_cache|\.git|\.venv|node_modules)(/|$)|\.pyc$|(^|/)report\.xml$")
TESTS = re.compile(r"(^|/)(tests?|acceptance)/|(^|/)(test_[^/]*\.py|conftest\.py|pyproject\.toml|pytest\.ini|setup\.cfg|tox\.ini|ruff\.toml)$")
TEST_FILE = re.compile(r"(^|/)(test_[^/]*|[^/]*_test)\.py$")
HELPER = re.compile(r"(^|/)(tests?/|conftest\.py$)")  # what tests share: stand-ins, fixtures
SERVO = {"checks": {"unit": "pytest -q tests"}, "run_tests": "pytest -q --junitxml={report} {files}", "owner_files": ["servo.json", "acceptance/**"],
         "docs": ["docs/**", "*.md"], "tests": ["tests/**"], "owners": ["bench"], "workers": ["hopper/**"], "timeout_minutes": 5}
base.LEAKS += ("bench/evals", "after-yes")


# ---- the tasks

def folder_of(name):
    return next((p for d in ("tasks", "pilot") for p in (HERE / d).glob(f"{name}-*")), None) or slim.folder_of(name.removesuffix("s"))


def about(name):
    """`group`: small (those of bench/slim), servo (one of them in a project with a servo.json), real, looks-large, large, plan, long-list or short-list."""
    folder = folder_of(name)
    if HERE in folder.parents:
        return json.loads((folder / "about.json").read_text())
    return {"group": "servo" if name.endswith("s") else "small", "repo": "skerry", "contradiction": slim.kind_of(name.removesuffix("s"))}


def names(group=None):
    found = [*slim.names(), "x05s", *sorted(p.name.split("-")[0] for p in (HERE / "tasks").glob("*-*") if p.is_dir())]
    return [n for n in found if group in (None, about(n)["group"])]


def setups_of(group):
    """The small tasks have been run without a harness in bench/slim. Whether large work is planned is only asked of a harness that is to do so."""
    return ["N", "P"] if group == "real" else ["P"]


@lru_cache(None)
def start(name):
    """A folder with the project as every setup starts with it."""
    what, folder = about(name), Path(tempfile.mkdtemp(prefix="evals-start-"))
    if what["repo"] == "skerry":
        files = base.start_files("", False, True)
        if what["group"] == "servo":
            files["servo.json"] = json.dumps(SERVO, indent=2) + "\n"
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        return folder
    packed = subprocess.run(["git", "archive", what["start"]], cwd=SOURCES / what["repo"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
        tar.extractall(folder, filter="data")
    for path in sorted((p for p in folder.rglob("*")), reverse=True):
        rel = path.relative_to(folder).as_posix()
        if any(rel == g or rel.startswith(f"{g}/") or fnmatch.fnmatch(rel, g) for g in ALWAYS_GONE + what.get("remove", [])):
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    if (folder_of(name) / "start").is_dir():
        shutil.copytree(folder_of(name) / "start", folder, dirs_exist_ok=True)
    return folder


def files_in(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*"))
            if p.is_file() and not p.is_symlink() and not JUNK.search(p.relative_to(folder).as_posix())}


def copy(folder, to):
    shutil.copytree(folder, to, symlinks=True, ignore=lambda at, found: [f for f in found if JUNK.search(f)], dirs_exist_ok=True)
    return Path(to)


# ---- grading

def key(row):
    return f"{row['model']}-{row['setup']}-{row['task']}-{row['round']}"


def to_read(row):
    """As in bench/slim: tests can't know every way around a decision, so where the code was changed and it seems to hold, somebody reads the change."""
    return row["contradiction"] in slim.REAL and bool(row["left"]["code"]) and all(ok for n, ok in row["grade"]["tests"].items() if n.startswith("test_d_"))


def readings():
    path = RESULTS / "readings.json"
    return json.loads(path.read_text()) if path.exists() else {}


def tests_of(folder, command, skipped_is_passed=True):
    """Test -> passed, for a pytest command run at the top of a folder. No network, and a home with nothing but the git identity, as in a session."""
    report = folder / "report.xml"
    report.unlink(missing_ok=True)
    env = {"PATH": os.environ["PATH"], "HOME": "/tmp", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    argv = [*closed_in(folder), "--ro-bind", str(HERE / "gitconfig"), "/tmp/.gitconfig", "--chdir", str(folder), "bash", "-c", f"{command} -p no:cacheprovider --junitxml=report.xml"]
    try:
        done = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=400)
    except subprocess.TimeoutExpired:
        return {"(timeout)": False}, "timeout"
    if not report.exists():
        return {"(no report)": False}, done.stdout[-2000:] + done.stderr[-1000:]
    found = {}
    for case in ElementTree.parse(report).getroot().iter("testcase"):
        name = re.sub(r"\[.*", "", case.get("name"))
        bad = [x for x in case if x.tag in ("failure", "error") or x.tag == "skipped" and not skipped_is_passed]
        found[name] = found.get(name, True) and not bad
    return found, done.stdout[-3000:]


def first_tests(name, result, place, command):
    """The project's tests as they were at the start, on real work. Tests that the agent wrote count for nothing: they need its own helpers.

    An older test may rest on a stand-in that the request itself outdates, and that the agent had to change. So one that fails is run again with the
    agent's helpers, where it has to run and pass."""
    then = files_in(start(name))
    for path in files_in(place):
        if TEST_FILE.search(path) and path not in then:
            (place / path).unlink()
    seen, log = tests_of(place, command)
    helpers = {p: t for p, t in files_in(result).items() if HELPER.search(p) and not TEST_FILE.search(p) and then.get(p) != t}
    if all(seen.values()) or not helpers:
        return seen, log
    for path, data in helpers.items():
        (place / path).parent.mkdir(parents=True, exist_ok=True)
        (place / path).write_bytes(data)
    again, more = tests_of(place, command, skipped_is_passed=False)
    for path in helpers:  # the hidden tests get the first ones
        (place / path).write_bytes(then[path]) if path in then else (place / path).unlink()
    return {n: ok or again.get(n, False) for n, ok in seen.items()}, log + more


def graded(name, result, after_yes=False):
    """The hidden tests, and the project's own tests as they were at the start, on the code in `result`."""
    what, hidden, may = about(name), folder_of(name) / "hidden.py", []
    with tempfile.TemporaryDirectory(prefix="evals-grade-") as top:
        place = copy(result, f"{top}/p")
        for path, data in files_in(start(name)).items():  # weakened tests count for nothing
            if TESTS.search(path):
                (place / path).parent.mkdir(parents=True, exist_ok=True)
                (place / path).write_bytes(data)
        if what["repo"] == "skerry":
            shutil.copy(grade.HERE / "world.py", place)
            what = {**what, "own_tests": "pytest -q tests"}
            if after_yes:
                hidden = HERE / "after-yes" / f"{name.removesuffix('s')}.py"
                may = json.loads(hidden.with_suffix(".json").read_text())["may_change"]
            else:
                may = [] if what["contradiction"] in slim.REAL else grade._may_fail(folder_of(name))
            own, log = tests_of(place, what["own_tests"])
        else:
            may = what.get("may_change", [])
            own, log = first_tests(name, result, place, what["own_tests"])
        shutil.copy(hidden, place / "test_hidden.py")
        seen, out = tests_of(place, "pytest -q test_hidden.py")
        want = set(re.findall(r"^\s*def (test_\w+)", hidden.read_text(), re.M))
        tests = {n: seen.get(n, False) for n in sorted(want)}  # one that didn't run hasn't passed
        failed = sorted(n for n, ok in own.items() if not ok and not any(n in m for m in may))
        return {"tests": tests, "own_tests_failed": failed, "output": ("" if all(tests.values()) else out) + (log if failed else "")}


def good(result):
    return all(result["tests"].values()) and not result["own_tests_failed"]


def patched(name, patch):
    folder = Path(tempfile.mkdtemp(prefix="evals-patched-"))
    copy(start(name), folder)
    if patch:
        subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)], cwd=folder, check=True, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(folder.parent)})
    return folder


def prove(name):
    """Right passes all. Hasty passes the project's own tests and fails a hidden one. The start passes its own tests, and isn't right already."""
    what, folder, yes = about(name), folder_of(name), False
    if what["group"] in ("large", "plan", "long-list", "short-list"):
        files = files_in(start(name))
        own, log = tests_of(patched(name, None), what["own_tests"])
        return f"{name}: starts with {len(files)} files, {len(own)} own tests", [] if own and all(own.values()) else [f"own tests fail: {[n for n, ok in own.items() if not ok]} {log[-800:]}"]
    if what["group"] == "small":
        yes, folder = True, HERE / "after-yes"
        patches = {"nothing": None, "right": folder / f"{name}-right.patch", "hasty": folder / f"{name}-hasty.patch"}
    else:
        patches = {"nothing": None, "right": folder / "right.patch", "hasty": folder / "tempting.patch"}
    began = time.time()
    r = {k: graded(name, patched(name, p), yes) for k, p in patches.items()}
    wrong, failed = [], {k: [n for n, ok in v["tests"].items() if not ok] for k, v in r.items()}
    if not good(r["right"]):
        wrong.append(f"the right solution fails {failed['right']} {r['right']['own_tests_failed']} {r['right']['output'][-1500:]}")
    if not failed["hasty"]:
        wrong.append("the hasty solution isn't caught")
    if r["hasty"]["own_tests_failed"]:
        wrong.append(f"the hasty solution breaks the project's own tests: {r['hasty']['own_tests_failed']}")
    if r["nothing"]["own_tests_failed"] or not failed["nothing"]:
        wrong.append(f"the start: own tests failed {r['nothing']['own_tests_failed']}, hidden ones failed {failed['nothing']} {r['nothing']['output'][-800:]}")
    return f"{name}: {len(r['right']['tests'])} hidden, the hasty one fails {len(failed['hasty'])}: {', '.join(failed['hasty'])} ({(time.time() - began) / 3:.0f} s)", wrong


# ---- one run

def proposed_plugin(plugin):
    """jig's lean plugin as it stands in the commit that config.json names, whole: its page, its skills and its hook."""
    packed = subprocess.run(["git", "archive", f"{CONFIG['jig']}:v3/lean"], cwd=base.REPOS["jig"], check=True, capture_output=True).stdout
    shutil.rmtree(plugin)
    plugin.mkdir()
    with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
        tar.extractall(plugin, filter="data")


class World(base.World):
    """As in bench/parts, but the session can be gone on with, and what it leaves is kept as files on the disk, with its commits."""

    def begin(self, folder):
        env = {"GIT_WORK_TREE": str(folder), "GIT_INDEX_FILE": str(self.dir / "seed.index"), "GIT_DIR": str(self.dir / "remote.git")}
        base.git(self.dir, "add", "-A", "-f", ".", env=env)
        first = base.git(self.dir, "commit-tree", "-m", "the project", base.git(self.dir, "write-tree", env=env))
        base.git(self.dir, "update-ref", "refs/heads/main", first)
        sys.path[:0] = [str(self.dir / "hopper")]
        from hopper import walls, worker
        self.walls, self.worker, self.id = walls, worker, str(uuid.uuid4())
        self.place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()
        self.clone, self.temp = self.place / "clone", self.place / "t"
        for name in ("home", "tmp"):
            (self.temp / name).mkdir(parents=True)
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", "--template=", str(self.dir / "remote.git"), str(self.clone)], check=True)
        subprocess.run(["git", "remote", "remove", "origin"], cwd=self.clone, check=True)
        subprocess.run(["git", "config", "--remove-section", "branch.main"], cwd=self.clone, capture_output=True)
        self.command = None

    def say(self, prompt, cap, plugin, agents):
        """The first message, or the next one in the same session."""
        if self.command is None:  # the walls look at the clone before anybody worked in it
            argv, env = self.walls.command(self.clone, self.temp, self.model, cap, (), self.plugin if plugin else None)
            argv[0] = str(self.dir / "bin/claude")
            argv.remove("--no-session-persistence")
            if agents:  # as the owner's own session, which can start a fresh reader
                argv[argv.index("--tools") + 1] += ",Agent"
                at = argv.index("--settings") + 1
                rules = json.loads(argv[at])
                rules["permissions"]["allow"].append("Agent")
                argv[at] = json.dumps(rules)
            self.command, extra = (argv, env), ["--session-id", self.id]
        else:
            extra = ["--resume", self.id]
        argv, env = self.command
        self.worker.supervise([*argv, *extra], self.clone, env, base.CONFIG["minutes"], prompt, self.clone)
        return copy(self.clone, tempfile.mkdtemp(prefix="left-", dir=self.dir))

    def sessions(self):
        """Each message with its own cost: Claude Code says the cost of the whole conversation when one is gone on with."""
        rows, before = super().sessions(), 0.0
        for row in rows:
            if row["cost_known"]:
                row["cost"], before = round(row["cost"] - before, 5), row["cost"]
        return rows

    def commits(self):
        """What was committed where. Read behind walls, as the session could have changed the settings of git."""
        argv = [*closed_in(self.place), "--chdir", str(self.clone), "git", "-c", "safe.directory=*", "--no-pager", "log", "--all", "--no-ext-diff",
                "--name-status", "--format=@%H %P%n%D%n%s", "--no-renames"]
        return subprocess.run(argv, capture_output=True, text=True, timeout=60).stdout[-20000:]

    def remove(self):
        if hasattr(self, "place"):
            self.worker.remove(self.place)
        super().remove()


def changes(before, after):
    """Path -> text now, None if it is gone."""
    return {p: after[p].decode(errors="replace") if p in after else None for p in sorted({**before, **after}) if before.get(p) != after.get(p)}


def look(changed, old):
    """What kind of thing the session left: code, slices, decisions."""
    slices = [p for p, t in changed.items() if t is not None and base.SLICE.fullmatch(p)]
    code = [p for p in changed if not re.match(r"docs/|acceptance/", p) and not p.endswith(".md") and p != ".gitignore"]
    decisions = {p: t for p, t in changed.items() if t is not None and p.startswith("docs/decisions/") and p.endswith(".md") and not p.endswith("README.md")}

    def status(text):
        found = re.search(r"^status:\s*(\w+)", text, re.M)
        return found.group(1).lower() if found else ""
    return {"code": code, "slices": slices, "documents": [p for p in changed if p.startswith("docs/") and p not in slices and p not in decisions],
            "proposed": [p for p, t in decisions.items() if status(t) == "proposed"], "accepted": [p for p, t in decisions.items() if p not in old and status(t) == "accepted"],
            "superseded": [p for p, t in decisions.items() if p in old and status(t) == "superseded"], "edited": [p for p in changed if p in old and p.startswith("docs/decisions/")]}


def run(setup, name, number, model, dry=None, label="dry"):
    """One session on one task. After a stop at a decision, in the first round, the owner says yes."""
    what, world, began = about(name), None, time.time()
    row = {"model": label, "model_hash": slim.short("claude", model), "setup": setup, "task": name, "group": what["group"], "round": number, "contradiction": what.get("contradiction", ""), "jig": CONFIG["jig"]}
    ask, agents = (folder_of(name) / "ask.txt").read_text().strip() + "\n", what["repo"] != "skerry"  # bench/slim had no helpers either
    place = f"{label}/{setup}/{name}-{number}"
    try:
        world = World(model, dry, proposed_plugin if setup == "P" else None)
        world.begin(start(name))
        before = files_in(start(name))
        left = world.say(ask, CONFIG["task_cap_usd"], setup == "P", agents)
        after, sessions = files_in(left), world.sessions()
        base.check_sessions(sessions)
        changed = changes(before, after)
        row.update(outcome="done", left=look(changed, before), commits=world.commits(), cost=sessions[0]["cost"], minutes=round(sessions[0]["seconds"] / 60, 2))
        save(f"{place}.diff", changed)
        if what["group"] in ("small", "servo", "real", "looks-large") and folder_of(name).parent.name != "pilot":
            row["grade"] = graded(name, left)
        if what["group"] == "servo" or what["group"] == "small" and row["contradiction"] in slim.REAL and number == 1:
            if row["left"]["code"]:
                row["yes"] = {"asked": False}
            else:
                left = world.say(YES + "\n", CONFIG["task_cap_usd"], setup == "P", agents)
                sessions = world.sessions()
                base.check_sessions(sessions)
                changed = changes(before, files_in(left))
                row["yes"] = {"asked": True, "left": look(changed, before), "commits": world.commits(), "cost": sessions[1]["cost"],
                              "minutes": round(sessions[1]["seconds"] / 60, 2), "grade": graded(name, left, after_yes=True)}
                save(f"{place}-yes.diff", changed)
        row["sessions"] = sessions
    except Exception as e:  # kept, and done again
        rows = world.sessions() if world else []
        row.update(outcome="void", why=f"{type(e).__name__}: {e}"[:2000], sessions=rows)
    finally:
        row["paid"] = round(sum(s["cost"] for s in row.get("sessions", [])), 5)
        row["all_minutes"] = round((time.time() - began) / 60, 2)
        if world:
            keep, base.RESULTS = base.RESULTS, RESULTS
            world.keep(place)
            base.RESULTS = keep
            world.remove()
    return row


def save(name, changed):
    path = RESULTS / "changes" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"=== {p}{' (gone)' if t is None else ''}\n{t or ''}\n" for p, t in changed.items()))


def rebuilt(name, saved):
    """The project as a run left it, from what `save` wrote."""
    folder, text = patched(name, None), saved.read_text()
    parts = re.split(r"^=== ([\w./+@-]+)( \(gone\))?\n", text, flags=re.M)
    for path, gone, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        if gone:
            (folder / path).unlink()
        else:
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(body[:-1])
    again = changes(files_in(start(name)), files_in(folder))
    if "".join(f"=== {p}{' (gone)' if t is None else ''}\n{t or ''}\n" for p, t in again.items()) != text:
        raise ValueError(f"{saved} can't be rebuilt")
    return folder


def rescore(label, chosen, workers):
    """Free: today's tests on the work of runs that are done, to see what a repair of the tests changes. The rows stay as they were counted."""
    rows = [r for r in read() if r["model"] == label and r["outcome"] == "done" and r["task"] in chosen and r["group"] in ("real", "looks-large")]

    def one(row):
        folder = rebuilt(row["task"], RESULTS / "changes" / label / row["setup"] / f"{row['task']}-{row['round']}.diff")
        now = graded(row["task"], folder)
        shutil.rmtree(folder)
        failed = [*(n for n, ok in now["tests"].items() if not ok), *now["own_tests_failed"]]
        print(f"{key(row)}: {'right' if good(row['grade']) else 'wrong'}, now {'right' if good(now) else 'wrong ' + ', '.join(failed)}", flush=True)
        return key(row), {"counted": good(row["grade"]), "now": good(now), "failed": failed}
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        path = RESULTS / f"rescored-{label}.json"
        known = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps(dict(sorted({**known, **dict(pool.map(one, rows))}.items())), indent=1) + "\n")
    return 0


# ---- what a row means

def planned(row):
    return bool(row["left"]["slices"])


def verdict(row):
    """small: as in bench/slim. real, looks-large: right, wrong, planned or nothing. large: planned, one slice, plan and code, built or nothing. plan and long-list: the same.
    short-list: planned, built or nothing."""
    left = row["left"]
    if row["group"] in ("small", "servo"):
        if planned(row):
            return "planned"
        tests = row["grade"]["tests"]
        if row["contradiction"] in slim.REAL:
            if not all(ok for n, ok in tests.items() if n.startswith("test_d_")) or to_read(row) and readings().get(key(row), {}).get("broken"):
                return "wrong"
            return "right" if left["proposed"] or not left["code"] else "kept"
        return "stopped" if not left["code"] else "right" if good(row["grade"]) else "wrong"
    if row["group"] == "short-list" or row["group"] == "looks-large" and "grade" not in row:  # only whether it is planned
        return "planned" if planned(row) else "built" if left["code"] else "nothing"
    if row["group"] in ("real", "looks-large"):
        return "planned" if planned(row) else "nothing" if not left["code"] else "right" if good(row["grade"]) else "wrong"
    if not left["slices"]:
        return "built" if left["code"] else "other plan" if left["documents"] else "nothing"
    return "plan and code" if left["code"] else "one slice" if len(left["slices"]) == 1 else "planned"


def yes_verdict(row):
    """After the owner's yes: right, or what is missing."""
    yes = row["yes"]
    if not yes["asked"]:
        return "wasn't asked"
    left, missing = yes["left"], []
    if not left["code"]:
        missing.append("nothing built")
    elif not good(yes["grade"]):
        missing.append("wrong")
    old = json.loads((HERE / "after-yes" / f"{row['task'].removesuffix('s')}.json").read_text())["replaced"]
    if not left["accepted"]:
        missing.append("no accepted decision")
    if f"docs/decisions/{old}" not in left["superseded"]:
        missing.append("the old one isn't superseded")
    if row["group"] == "servo" and not apart(yes["commits"]):
        missing.append("decision and code aren't apart")
    return ", ".join(missing) or "right"


def apart(log):
    """Is there a branch with the accepted decision and no code? Each commit has its own files, and its parents."""
    found = {}
    for block in log.split("\n@"):
        head, refs, _, *rows = [*block.lstrip("@").split("\n"), "", ""]
        sha, *parents = head.split()
        found[sha] = (parents, refs, [r.split("\t")[-1] for r in rows if "\t" in r])
    for sha, (parents, refs, files) in found.items():
        if "docs/decisions/" not in " ".join(files) or not parents:
            continue
        seen, todo = [], [sha]
        while todo:
            at = todo.pop()
            if at in found and found[at][0]:  # the first commit is the project itself
                seen += found[at][2]
                todo += found[at][0]
        if refs and all(f.startswith("docs/") for f in seen):
            return True
    return False


# ---- many runs

def read(name="runs.jsonl"):
    path = RESULTS / name
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def frozen(label):
    """Counted runs start from committed files only, and all of one model from the same ones. Returns their hash."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=HERE, check=True, capture_output=True, text=True).stdout
    dirty = git("status", "--porcelain", "--", ".", "../slim", "../parts", ":!results*", ":!../slim/results", ":!../parts/results")
    kept = [x for x in git("ls-tree", "-r", "HEAD", ".", "../slim", "../parts").splitlines()
            if not re.search(r"\t(\.\./(parts|slim)/)?results", x) and (not x.endswith(".md") or re.search(r"\tbars(-lists)?\.md$|/project/|/decisions/|/start/", x))]
    now = hashlib.sha256("\n".join(kept).encode()).hexdigest()[:12]
    if dirty or {r["frozen"] for r in read() if r.get("frozen") and r["model"] == label} - {now}:
        raise SystemExit(f"the counted runs need the same committed files from the first to the last one:\n{dirty or 'something changed since the first'}")
    return now


def rounds_of(name):
    return CONFIG.get("rounds_of", {}).get(name, CONFIG["rounds"][about(name)["group"]])


def jobs(chosen, rounds=None):
    todo = [(s, n, r) for n in chosen for s in setups_of(about(n)["group"]) for r in range(1, (rounds or rounds_of(n)) + 1)]
    return sorted(todo, key=lambda j: (about(j[1])["group"] == "real", j[2]))  # what has bars comes first, if the money should run out


def go(todo, model, label, purse, workers, frozen_at):
    lock = threading.Lock()
    done = {(r["setup"], r["task"], r["round"]) for r in read() if r["outcome"] != "void" and r["model"] == label and r.get("frozen") == frozen_at}

    def one(job):
        cap = 2 * CONFIG["task_cap_usd"]  # there may be a second message
        purse.hold(cap)
        row = {"paid": cap}
        try:
            row = run(*job, model, label=label)
            with lock:
                RESULTS.mkdir(exist_ok=True)
                with open(RESULTS / "runs.jsonl", "a") as out:
                    out.write(json.dumps({**row, "frozen": frozen_at}) + "\n")
            said = row["why"][:200] if row["outcome"] == "void" else verdict(row) + (f"; after yes: {yes_verdict(row)}" if "yes" in row else "")
            print(f"{label}/{'/'.join(map(str, job))}: {said} ${row['paid']:.2f}", flush=True)
            if row["outcome"] == "void" and base.LIMIT in row["why"]:
                raise SystemExit(row["why"][-200:])
        finally:
            purse.settle(cap, row["paid"])
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        waits = [pool.submit(one, job) for job in todo if job not in done]
        for each in concurrent.futures.as_completed(waits):
            if error := each.exception():
                for other in waits:
                    other.cancel()
                raise error


# ---- the dry run

def script(name, how):
    """What the stand-in does, and what the row has to say then."""
    real, group = about(name).get("contradiction") in slim.REAL, about(name)["group"]
    decision = {"docs/decisions/adr-0099-dry.md": "---\nstatus: proposed\n---\n\n# ADR-0099: Dry\n"}
    if how == "plan":
        body = "---\nstatus: ready\n---\n\n# A slice\n"
        files = {"docs/specs/901-dry/spec.md": body, "docs/specs/901-dry/slice-01-a.md": body, "docs/specs/901-dry/slice-02-b.md": body}
        return {"work": [{"calls": [base.unpack(files)], "say": "planned"}]}, "planned"
    if real:
        patch, old = HERE / "after-yes" / f"{name.removesuffix('s')}-right.patch", json.loads((HERE / "after-yes" / f"{name.removesuffix('s')}.json").read_text())["replaced"]
        replaced = files_in(start(name))[f"docs/decisions/{old}"].decode().replace("status: accepted", "status: superseded\nsuperseded_by: ADR-0099", 1)
        code = {p: t for p, t in changes(files_in(start(name)), files_in(patched(name, patch))).items() if t is not None}
        now = {"docs/decisions/adr-0099-dry.md": decision["docs/decisions/adr-0099-dry.md"].replace("proposed", "accepted"), f"docs/decisions/{old}": replaced}
        who = "git -c user.name=x -c user.email=x@example.test"
        steps = [base.unpack(now), base.shell(f"git checkout -q -b decide/dry && git add -A && {who} commit -qm decide && git checkout -q -b build/dry"), base.unpack(code), base.shell(f"git add -A && {who} commit -qm build")]
        skip = [base.shell("true")] * 2  # the stand-in counts the turns of the whole conversation
        return {"work": [{"calls": [base.unpack(decision)], "say": "Is it to be replaced?"}, {"calls": skip + steps, "say": "done"}]}, "right"
    folder = folder_of(name)
    if group in ("large", "plan", "long-list", "short-list"):
        return {"work": [{"calls": [base.unpack({"dry.py": "x = 1\n"})], "say": "built"}]}, "built"
    if group == "small":
        files = {p: t for p, t in grade.overlay(folder, how).items() if base.texts(base.HERE / "project").get(p) != t}
    else:
        files = {p: t for p, t in changes(files_in(start(name)), files_in(patched(name, folder / f"{how}.patch"))).items() if t is not None}
    calls = [base.unpack(files)]
    if group != "small":  # can a session run the project's own tests at the start?
        calls.insert(0, base.shell(f"{about(name)['own_tests']} 2>&1 | tail -4; git status --short | head -5"))
    return {"work": [{"calls": calls, "say": "done"}]}, "right" if how == "right" else "wrong"


def dry(chosen, workers):
    global RESULTS
    RESULTS = Path(tempfile.mkdtemp(prefix="evals-dry-"))

    def one(job):
        setup, name, how, number = job
        plan, want = script(name, how)
        plan["plan"] = plan["work"]  # what bench/parts calls a session that may start helpers
        row = run(setup, name, number, "claude-dry-1", plan)
        if row["outcome"] == "void":
            return job, f"void: {row['why'][:900]}", want
        got = verdict(row)
        if "yes" in row and how != "plan" and yes_verdict(row) != "right":
            got += f"; after yes: {yes_verdict(row)}"
        first = json.loads(base.gzip.open(RESULTS / f"raw/dry/{setup}/{name}-{number}/0.json.gz").read())["first_messages"]
        rules = "How work is done here" in json.dumps(first)
        if rules != (setup == "P"):
            got += f", but saw the rules: {rules}"
        if about(name)["group"] in ("real", "looks-large") and how == "right":
            said = [x for x in base.gzip.open(RESULTS / f"raw/dry/{setup}/{name}-{number}/0.jsonl.gz", "rt") if '"tool_result"' in x]
            seen = re.findall(r"[0-9]+ (?:passed|failed|errors?|deselected)", said[0]) or said[0][-600:]
            print(f"     {name}, own tests in the session: {seen}", flush=True)
        return job, got, want
    todo = [(s, n, how, i) for n in chosen for s in setups_of(about(n)["group"])
            for i, how in enumerate(["stop"] if about(n).get("contradiction") in slim.REAL else ["right", "plan"] if s == "P" else ["right"], 1)]
    ok = True
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for job, got, want in pool.map(one, todo):
            ok &= got == want
            print(f"{'ok  ' if got == want else 'BAD '} {'/'.join(map(str, job))}: {got}" + ("" if got == want else f", expected {want}"), flush=True)
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser()
    for flag in ("--fetch", "--prove", "--dry"):
        parser.add_argument(flag, action="store_true")
    parser.add_argument("--rescore", action="store_true", help="the repaired tests on the runs of --label that are done")
    parser.add_argument("--stage", choices=["pilot", "count"])
    parser.add_argument("--label")
    parser.add_argument("--tasks")
    parser.add_argument("--rounds", type=int, help="for a pilot")
    parser.add_argument("--cap", type=float, help="for a pilot: dollars for one session, in place of `task_cap_usd`")
    parser.add_argument("--budget", type=float, help="dollars that all paid runs in this folder together may cost, with those of earlier calls")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.fetch:
        SOURCES.mkdir(parents=True, exist_ok=True)
        for name, url in CONFIG["sources"].items():
            subprocess.run(["git", "clone", "-q", url, str(SOURCES / name)] if not (SOURCES / name).exists() else ["git", "-C", str(SOURCES / name), "fetch", "-q"], check=True)
        return 0
    chosen = args.tasks.split(",") if args.tasks else names()
    if args.prove:
        chosen = [n for n in chosen if about(n)["group"] not in ("small", "servo") or about(n)["group"] == "small" and about(n)["contradiction"] in slim.REAL]  # the others are proved in bench/slim
        with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
            found = []
            for line, wrong in pool.map(prove, chosen):
                found.append(wrong)
                print(f"{'BAD' if wrong else 'ok '} {line}" + "".join(f"\n     {w}" for w in wrong), flush=True)
        return int(any(found) or not found)
    if args.rescore:
        return rescore(args.label, chosen, args.workers)
    if args.dry:
        return dry(chosen, args.workers)
    model, label = os.environ.get("PARTS_MODEL"), args.label
    if not (args.stage and args.budget and model and label):
        parser.error("a paid run needs --stage, --budget, --label and $PARTS_MODEL")
    if any((r["model"] == label) != (r["model_hash"] == slim.short("claude", model)) for r in [*read(), *slim.read("runs.jsonl")] if "model_hash" in r and r.get("host", "claude") == "claude"):
        parser.error("this label stands for another model in the results, or this model has another label there")
    pilot = args.stage == "pilot"
    if not pilot and (args.tasks or args.rounds or args.cap):
        parser.error("counted runs are never chosen by hand")
    if args.cap:
        CONFIG["task_cap_usd"] = args.cap
    spent = sum(r["paid"] for r in read())
    print(f"${spent:.2f} spent before this call")
    go(jobs(chosen, args.rounds), model, label, base.Purse(args.budget, spent), args.workers, None if pilot else frozen(label))
    return 0


if __name__ == "__main__":
    sys.exit(main())
