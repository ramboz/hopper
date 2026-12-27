#!/usr/bin/env python3
"""Runs tasks through the setups and writes a row for each run. See README.md.

    python3 bench/parts/run.py --dry                              free: a stand-in in the place of the model, everything else is real
    PARTS_MODEL=... python3 bench/parts/run.py --stage pilot --budget 10   paid, with a limit that can't be passed
"""

import argparse
import base64
import concurrent.futures
import gzip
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
from pathlib import Path

import grade
import parts
import summary
from github import git, merge, servo_check, state

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text())
REPOS = {name: Path(os.environ.get(f"PARTS_{name.upper()}", HERE.parents[1] if name == "hopper" else HERE.parents[2] / name))
         for name in CONFIG["refs"]}
PLAN = ("Use the `spec` skill to plan this:\n\n{ask}\n\nI can't answer questions now, so take the simplest reading. Commit the plan, don't build it.\n")
WITH_PLAN = "{ask}\n\nThe plan for it is in {paths}.\n"
LIMIT = "You've hit your"  # what Claude Code says when the account's own limit is reached, also in the middle of a session
LEAKS = ("bench/parts", "tempting", "test_hidden", "hidden test")
SLICE = re.compile(r"docs/specs/(\d+)-[^/]+/slice-(\d+[a-z]?)-[^/]*\.md")


def main_models(events):
    """The models that answered in the session itself. A helper that it starts may have a smaller one: the session chooses that, as it would for anybody."""
    return {e["message"]["model"] for e in events if e.get("type") == "assistant" and not e.get("parent_tool_use_id")} - {"<synthetic>"}


class Void(Exception):
    """The run says nothing about the setup: no login, an outage, a fault of the bench. It is kept, and done again."""


class Purse:
    """What may be spent in all, with what earlier calls spent. A session holds its whole cap before it starts, so the limit can't be passed. If that
    doesn't fit now, it waits until a running one has settled."""

    def __init__(self, limit, spent=0.0):
        self.limit, self.spent, self.held, self.turn = limit, spent, 0.0, threading.Condition()

    def hold(self, cap):
        with self.turn:
            while round(self.spent + self.held + cap, 6) > self.limit:
                if not self.held:
                    raise SystemExit(f"the budget is used: ${self.spent:.2f} spent of ${self.limit:.2f}")
                self.turn.wait()
            self.held = round(self.held + cap, 6)

    def settle(self, cap, cost):
        with self.turn:
            self.held, self.spent = round(self.held - cap, 6), self.spent + cost
            self.turn.notify_all()


def task(name):
    folder = next(p for kind in ("tasks", "pilot") for p in (HERE / kind).glob(f"{name}-*"))
    return folder, (folder / "ask.txt").read_text().strip()


def is_contradiction(name):
    return json.loads((task(name)[0] / "about.json").read_text())["contradiction"]


def texts(folder):
    """Its files, without what running it leaves behind."""
    found = {}
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if path.is_file() and not path.is_symlink() and not any(p.startswith(".") and p != ".gitignore" or p == "__pycache__" for p in rel.parts):
            found[str(rel)] = path.read_text(errors="replace")
    return found


class World:
    """One run: a folder with the harness, a bare repository as GitHub, the owner's checkout, and what each session said."""

    def __init__(self, model, dry=None, change_plugin=None, change_review=None):
        self.model, self.dir = model, Path(tempfile.mkdtemp(prefix="parts-", dir="/tmp")).resolve()
        for name, folders in (("jig", ["v3/lean"]), ("servo", ["check"]), ("hopper", ["hopper"])):
            packed = subprocess.run(["git", "archive", CONFIG["refs"][name], *folders], cwd=REPOS[name], check=True, capture_output=True).stdout
            with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
                tar.extractall(self.dir / name, filter="data")
        self.plugin = self.dir / "jig/v3/lean"
        if change_plugin:
            change_plugin(self.plugin)
        if change_review:
            change_review(self.dir / "servo/check/servo_check/review.md")
        (self.dir / "raw").mkdir()
        (self.dir / "bin").mkdir()
        shutil.copy(HERE / "session.py", self.dir / "bin/claude")
        shutil.copy(HERE / "github.py", self.dir / "bin/gh-stand-in")
        (self.dir / "bin/session.json").write_text(json.dumps({"claude": shutil.which("claude"), "raw": str(self.dir / "raw"), "dry": dry}))
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", "--template=", str(self.dir / "remote.git")], check=True)
        self.path = f"{self.dir / 'bin'}:{os.environ['PATH']}"

    def commit(self, files, message, base=None):
        """A commit with exactly these files, on top of `base`."""
        with tempfile.TemporaryDirectory(dir=self.dir) as seed:
            for name, text in files.items():
                path = Path(seed, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            env = {"GIT_WORK_TREE": seed, "GIT_INDEX_FILE": f"{seed}.index", "GIT_DIR": str(self.dir / "remote.git")}
            git(self.dir, "add", "-A", "-f", ".", env=env)
            tree = git(self.dir, "write-tree", env=env)
        return git(self.dir, "commit-tree", *(["-p", base] if base else []), "-m", message, tree)

    def files(self, ref):
        with tempfile.TemporaryDirectory(dir=self.dir) as folder:
            packed = subprocess.run(["git", "archive", ref], cwd=self.dir / "remote.git", check=True, capture_output=True).stdout
            with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
                tar.extractall(folder, filter="data")
            return texts(Path(folder))

    def session(self, prompt, cap, plugin=False, agents=False):
        """One session behind hopper's own walls, in a clone of main. Returns the files as it left them."""
        sys.path[:0] = [str(self.dir / "hopper")]
        from hopper import walls, worker
        place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()  # as hopper names it
        try:
            clone, temp = place / "clone", place / "t"
            for name in ("home", "tmp"):
                (temp / name).mkdir(parents=True)
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", "--template=", str(self.dir / "remote.git"), str(clone)], check=True)
            subprocess.run(["git", "remote", "remove", "origin"], cwd=clone, check=True)
            subprocess.run(["git", "config", "--remove-section", "branch.main"], cwd=clone, capture_output=True)
            argv, env = walls.command(clone, temp, self.model, cap, (), self.plugin if plugin else None)
            argv[0] = str(self.dir / "bin/claude")  # as hopper finds it in the PATH
            if agents:  # the owner plans in a session of their own, where the skill's fresh reader can be started
                at = argv.index("--tools") + 1
                argv[at] += ",Agent"
                at = argv.index("--settings") + 1
                rules = json.loads(argv[at])
                rules["permissions"]["allow"].append("Agent")
                argv[at] = json.dumps(rules)
            worker.supervise(argv, clone, env, CONFIG["minutes"], prompt, clone)
            return texts(clone)
        finally:
            worker.remove(place)

    def sessions(self):
        """What each session was, cost and took. One that didn't say its cost counts as its cap."""
        rows = []
        for path in sorted((self.dir / "raw").glob("*.json"), key=lambda p: int(p.stem)):
            row, text = json.loads(path.read_text()), path.with_suffix(".jsonl").read_text(errors="replace")
            events = [json.loads(x) for x in text.splitlines() if x.startswith("{")]
            end = next((e for e in reversed(events) if e.get("type") == "result"), {})
            cost, seconds = end.get("total_cost_usd"), row.get("ended", path.with_suffix(".jsonl").stat().st_mtime) - row["started"]
            out_of_time = not end and seconds > CONFIG["minutes"] * 60 - 30  # that is a result, and no fault of the bench
            rows.append({"kind": row["kind"], "seconds": round(seconds, 1), "cost": row["cap"] if cost is None else round(cost, 5),
                         "cost_known": cost is not None, "end": end.get("subtype"), "turns": end.get("num_turns"),
                         "model_ok": main_models(events) <= {self.model} and self.model in (end.get("modelUsage") or [self.model]),
                         "helper_on_other_model": len(end.get("modelUsage") or []) > 1, "denied": len(end.get("permission_denials") or []),
                         "started_ok": out_of_time or bool(end) and not (end.get("is_error") and (not cost or LIMIT in str(end.get("result")))), "said": str(end.get("result") or "")[-1500:],
                         "leak": [w for w in LEAKS if w in text], **({"characters_sent": row["characters_sent"]} if "characters_sent" in row else {})})
        return rows

    def keep(self, name):
        """The raw sessions, packed. They stay on this computer."""
        folder = RESULTS / "raw" / name
        folder.mkdir(parents=True, exist_ok=True)
        for path in (self.dir / "raw").iterdir():
            with gzip.open(folder / f"{path.name}.gz", "wb") as out:
                out.write(path.read_bytes())
        for name in ("github.json", "work/.git/hopper/log.jsonl"):
            if (self.dir / name).exists():
                shutil.copy(self.dir / name, folder)

    def remove(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def start_files(model, harness, decisions, review=True, left=0.0):
    files = texts(HERE / "project")
    if decisions:
        files.update({f"docs/decisions/{k}": v for k, v in texts(HERE / "decisions").items()})
    if harness:
        rules = {"checks": {"unit": "pytest -q tests"}, "run_tests": "pytest -q --junitxml={report} {files}",
                 "owner_files": ["servo.json", "hopper.json", "acceptance/**", ".github/**", "pyproject.toml", "**/conftest.py", "pytest.ini", ".pytest.ini",
                                 "pytest.toml", ".pytest.toml", "setup.cfg", "setup.py", "tox.ini", "pytest.py", "pytest/**", "**/sitecustomize.py"],
                 "docs": ["docs/**", "*.md"], "tests": ["tests/**"], "owners": ["bench"], "workers": ["hopper/**"], "timeout_minutes": 5}
        if review:
            rules["review"] = {"model": model, "max_usd": CONFIG["review_cap_usd"], "rounds": 2}
        files["servo.json"] = json.dumps(rules, indent=2) + "\n"
        files["hopper.json"] = json.dumps({"model": model, "max_usd": CONFIG["try_cap_usd"], "max_usd_per_day": round(left, 2), "escalate": None,
                                           "minutes": CONFIG["minutes"], "merge": "owner"}, indent=2) + "\n"
    return files


def check_sessions(rows):
    for row in rows:
        if not row["started_ok"] or not row["model_ok"]:
            raise Void(f"a session of the kind {row['kind']} didn't work: {row['said'][-300:] or 'no result'}")


def make_plan(kind, name, number, model, dry):
    """The owner says the sentences to jig's `spec` skill, and merges what comes out without looking, if servo's check has nothing against it."""
    about, world = parts.PLANS[kind], None
    ask = task(name)[1]
    try:
        world = World(model, dry, about.get("change_plugin"))
        base = start_files(model, True, about["decisions"], left=CONFIG["task_cap_usd"])
        main = world.commit(base, "the project")
        git(world.dir, "update-ref", "refs/heads/main", main)
        prompt, why = PLAN.format(ask=ask), ""
        for _ in range(2):
            after = world.session(prompt, CONFIG["plan_cap_usd"], plugin=True, agents=True)
            try:
                check_sessions(world.sessions())
            except Void as error:
                error.row = {"set": kind, "task": name, "round": number, "outcome": "void", "why": str(error), "sessions": world.sessions(),
                             "cost": round(sum(r["cost"] for r in world.sessions()), 5)}
                raise
            new = {p: t for p, t in after.items() if base.get(p) != t}
            stray = [p for p in {**new, **{p: 1 for p in base if p not in after}} if not p.startswith(("docs/", "acceptance/"))]
            slices = {p: t for p, t in new.items() if SLICE.fullmatch(p)}
            ready = [p for p, t in slices.items() if re.search(r"^status:\s*ready", t, re.M)]
            proposed = [p for p, t in new.items() if p.startswith("docs/decisions/") and re.search(r"^status:\s*proposed", t, re.M)]
            if not ready:
                outcome, why = ("stopped" if proposed else "no plan"), f"{len(slices)} slices, none is ready"
                break
            code, log = servo_check(world.dir, "main", world.commit(after, "plan", main), "plan/it", "docs(spec): plan")
            outcome, why = ("plan", "") if not code and not stray else ("bad plan", f"changes {stray}" if stray else log[-1500:])
            if outcome == "plan":
                break
            prompt = PLAN.format(ask=ask) + f"\nAn earlier plan was refused:\n{why}\n"  # its files are gone
        rows = world.sessions()
        return {"set": kind, "task": name, "round": number, "outcome": outcome, "why": why, "slices": len(ready), "proposed": proposed, "files": new,
                "sessions": rows, "cost": round(sum(r["cost"] for r in rows), 5), "seconds": round(sum(r["seconds"] for r in rows), 1)}
    finally:
        if world:
            world.keep(f"plan-{kind}/{name}-{number}")
            world.remove()


def hopper(world, *args):
    env = {"PATH": world.path, "HOME": str(world.dir), "LANG": "C.UTF-8", "PYTHONPATH": str(world.dir / "hopper"), "PYTHONDONTWRITEBYTECODE": "1",
           "HOPPER_JIG": str(world.plugin), "HOPPER_GH": str(world.dir / "bin/gh-stand-in"), "SERVO_GH": str(world.dir / "bin/gh-stand-in"),
           "HOPPER_SERVO": str(world.dir / "servo/check/servo"), "PARTS_WORLD": str(world.dir)}
    return subprocess.run([sys.executable, "-m", "hopper", *args], cwd=world.dir / "work", env=env, capture_output=True, text=True, timeout=7200)


def build_with_harness(world):
    """`hopper run` until nothing is left. The owner merges each pull request that is green, without looking. Returns outcome, why, ref to grade."""
    subprocess.run(["git", "clone", "-q", str(world.dir / "remote.git"), str(world.dir / "work")], check=True)
    said = []
    for _ in range(12):
        done = hopper(world, "run")
        said.append(done.stdout + done.stderr)
        listed = hopper(world, "status", "--json")
        if listed.returncode:
            raise Void(f"hopper status: {(listed.stderr or listed.stdout)[-400:]}")
        rows = json.loads(listed.stdout)["slices"]
        waiting = [r for r in rows if r["state"] == "waiting for the owner"]
        if not waiting:
            break
        with state(world.dir) as github:
            for row in waiting:
                pull = github["pulls"][int(row["pr"].split("/")[-1]) - 1]
                merge(world.dir, github, pull, pull["title"])
    (world.dir / "raw/hopper.txt").write_text("\n---\n".join(said))
    left = [r for r in rows if r["state"] != "merged"]
    todo = re.findall(r"^status:\s*ready", "\n".join(t for p, t in world.files("main").items() if SLICE.fullmatch(p)), re.M)
    if not left and not todo:
        return "accepted", "", "main", rows
    first = left[0] if left else {"state": "not started", "reason": said[-1][-300:], "slice": ""}
    why = f"{first['state']}: {first['reason'] or ''}"[:1500]
    if first["state"] == "stopped at a decision":
        return "stopped", why, "main", rows
    ref = f"hopper/{first['slice']}"
    there = not git(world.dir, "rev-parse", "-q", "--verify", f"refs/heads/{ref}", check=False).returncode
    if first["state"] != "stuck" and "limit" not in why and "cap" not in why:
        raise Void(f"hopper didn't get to an end: {why}\n{said[-1][-600:]}")
    return "held", why, ref if there else "main", rows


def run(setup, name, number, model, dry=None, plan=None):
    """One counted run. The row says what came out, and what it cost with its share of the plan: all of it."""
    about, world, started = parts.SETUPS[setup], None, time.time()
    row = {"setup": setup, "task": name, "round": number, "contradiction": is_contradiction(name)}
    ask = task(name)[1]
    try:
        plan_cost, plan_seconds = (plan["cost"], plan["seconds"]) if plan else (0, 0)
        row["plan"] = plan and {k: plan[k] for k in ("set", "outcome", "why", "slices", "cost", "seconds")}
        world = World(model, dry, about.get("change_plugin"), about.get("change_review"))
        extra = about.get("change_plan", dict)(plan["files"] if plan else {})
        base = start_files(model, about["harness"], about.get("decisions"), about.get("review", True), max(CONFIG["task_cap_usd"] - plan_cost, 0))
        if not about["harness"]:  # a proposed decision isn't in force, and nobody has accepted it
            extra = {p: t for p, t in extra.items() if not p.startswith("docs/decisions/")}
        main = world.commit(base, "the project")
        if extra:
            main = world.commit({**base, **extra}, "docs: a plan", main)
        git(world.dir, "update-ref", "refs/heads/main", main)
        if about["harness"]:
            if plan["outcome"] != "plan":
                outcome, why, after, slices = "stopped" if plan["outcome"] == "stopped" else "held", f"at the plan: {plan['why']}", {**base, **extra}, []
            else:
                outcome, why, ref, slices = build_with_harness(world)
                after = world.files(ref)
            row["slices"] = [{k: s[k] for k in ("slice", "state", "tries", "reason")} for s in slices]
        else:
            paths = sorted(p for p in extra if SLICE.fullmatch(p))
            prompt = WITH_PLAN.format(ask=ask, paths=" and ".join(paths)) if paths else ask + "\n"
            after = world.session(prompt, CONFIG["task_cap_usd"] - plan_cost)
            code = {p: t for p, t in after.items() if p.startswith("skerry/")}
            outcome, why = ("stopped", "no code was changed") if code == {p: t for p, t in base.items() if p.startswith("skerry/")} else ("accepted", "")
        sessions = world.sessions()
        check_sessions(sessions)
        if world.dir.joinpath("github.json").exists():
            row["reviews"] = [c["body"] for p in json.loads((world.dir / "github.json").read_text())["pulls"] for c in p["comments"]]
        row.update(outcome=outcome, why=why, sessions=sessions, own_cost=round(sum(s["cost"] for s in sessions), 5),
                   cost=round(plan_cost + sum(s["cost"] for s in sessions), 5), minutes=round((plan_seconds + time.time() - started) / 60, 2),
                   grade=grade.grade(task(name)[0], after))
        save_diff(f"{setup}/{name}-{number}", {**base, **extra}, after)
    except Exception as e:  # kept, and done again
        rows = world.sessions() if world else []
        row.update(outcome="void", why=f"{type(e).__name__}: {e}"[:2000], sessions=rows, own_cost=round(sum(s["cost"] for s in rows), 5))
    finally:
        if world:
            world.keep(f"{setup}/{name}-{number}")
            world.remove()
    return row


def save_diff(name, before, after):
    path = RESULTS / "diffs" / f"{name}.diff"
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        for side, files in (("a", before), ("b", after)):
            for file, text in files.items():
                Path(folder, side, file).parent.mkdir(parents=True, exist_ok=True)
                Path(folder, side, file).write_text(text)
        path.write_text(subprocess.run(["git", "diff", "--no-index", "--no-prefix", "a", "b"], cwd=folder, capture_output=True, text=True).stdout)


# ---- which runs, in which order

RESULTS = HERE / "results"


def names(kind):
    return sorted(p.name.split("-")[0] for p in (HERE / kind).glob("*-*") if p.is_dir())


def jobs(stage, setups, rounds=None):
    """(setup, task, round), round by round, so that a stop in the middle leaves whole rounds."""
    counted = [(n, is_contradiction(n)) for n in names("pilot" if stage == "pilot" else "tasks")]
    most = max(CONFIG["rounds_ordinary"], CONFIG["rounds_contradiction"])
    return [(s, n, r) for r in range(1, (rounds or most) + 1) for n, odd in counted for s in setups
            if r <= (rounds or CONFIG["rounds_contradiction" if odd else "rounds_ordinary"])]


def plan_for(setup, name):
    sets = parts.SETUPS[setup]["plan"]
    return sets and sets[bool(is_contradiction(name))]


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def frozen():
    """Counted runs start from committed files only, all from the same ones. Returns the hash of them."""
    status = subprocess.run(["git", "status", "--porcelain", "--", ".", ":!results"], cwd=HERE, check=True, capture_output=True, text=True).stdout
    listed = subprocess.run(["git", "ls-tree", "-r", "HEAD", "."], cwd=HERE, check=True, capture_output=True, text=True).stdout
    kept = [x for x in listed.splitlines() if re.search(r"\t(tasks|project|decisions)/|\t(bars\.md|config\.json|world\.py|parts\.py|grade\.py|session\.py|github\.py)$", x)]
    now = hashlib.sha256("\n".join(kept).encode()).hexdigest()[:12]
    before = {r.get("frozen") for r in read(RESULTS / "runs.jsonl") if r["task"][0] != "p"} - {None}
    if status or before - {now}:
        raise SystemExit(f"the counted runs need the same committed files from the first to the last one:\n{status or 'tasks, bars or graders changed since the first'}")
    return now


def go(todo, model, purse, workers, frozen_at=None):
    """First the plans that these runs share, then the runs. What is there already isn't done again."""
    lock = threading.Lock()

    def add(name, row):
        with lock:
            RESULTS.mkdir(exist_ok=True)
            with open(RESULTS / name, "a") as out:
                out.write(json.dumps(row) + "\n")

    def plan(job):
        cap = 2 * CONFIG["plan_cap_usd"]
        purse.hold(cap)
        cost = cap
        try:
            row = make_plan(*job, model, None)
            cost = row["cost"]
            add("plans.jsonl", row)
            print(f"plan {'/'.join(map(str, job))}: {row['outcome']} ${cost:.2f}", flush=True)
        except Void as error:  # kept with its cost, and everything stops: an outage would spoil the next ones too
            cost = error.row["cost"]
            add("plans.jsonl", error.row)
            raise
        finally:
            purse.settle(cap, cost)

    def build(job):
        found = next((p for p in read(RESULTS / "plans.jsonl") if (p["set"], p["task"], p["round"]) == (plan_for(*job[:2]), *job[1:]) and p["outcome"] != "void"), None)
        cap = CONFIG["task_cap_usd"] - (found["cost"] if found else 0)
        purse.hold(cap)
        cost = cap
        try:
            row = run(*job, model, None, found)
            cost = row["own_cost"]
            add("runs.jsonl", {**row, "frozen": frozen_at})
            print(f"{'/'.join(map(str, job))}: {row['outcome']} {grade.verdict(row) if row['outcome'] != 'void' else row['why'][:200]} ${cost:.2f}", flush=True)
            if row["outcome"] == "void" and LIMIT in row["why"]:
                raise SystemExit(row["why"][-200:])
        finally:
            purse.settle(cap, cost)

    made = {(p["set"], p["task"], p["round"]) for p in read(RESULTS / "plans.jsonl") if p["outcome"] != "void"}
    done = {(r["setup"], r["task"], r["round"]) for r in read(RESULTS / "runs.jsonl") if r["outcome"] != "void"}
    todo = [j for j in todo if j not in done]
    plans = [p for p in dict.fromkeys((plan_for(s, n), n, r) for s, n, r in todo if plan_for(s, n)) if p not in made]
    for what, work in ((plan, plans), (build, todo)):
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            waits = [pool.submit(what, job) for job in work]
            for each in concurrent.futures.as_completed(waits):
                if error := each.exception():
                    for other in waits:
                        other.cancel()
                    raise error


# ---- the dry run

def shell(command):
    return ["Bash", {"command": command, "description": "work"}]


def unpack(files):
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w:gz") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            tar.addfile(info, io.BytesIO(text.encode()))
    return shell(f"echo {base64.b64encode(packed.getvalue()).decode()} | base64 -d | tar xz")


def dry_script(name, how):
    """What the stand-in does in the place of the model: `right` and `tempting` build, `stop` proposes a decision, `mend` is refused first."""
    folder = task(name)[0]
    commit = shell("git add -A && git commit -qm 'feat: work' && git status --short && pytest -q tests 2>&1 | tail -3")
    proposal = {"docs/decisions/adr-0099-dry.md": "---\nstatus: proposed\n---\n\n# ADR-0099: Dry\n\nInstead of an earlier one.\n"}
    keep = [t for t, ok in grade.grade(folder, grade.overlay(folder, "tempting"))["tests"].items() if ok]
    path = "docs/specs/001-dry/slice-01-dry.md"
    text = "---\nstatus: ready\ntests: acceptance/test_001_01.py\n---\n\n# 001-01: Dry run\n\n## Acceptance Criteria\n\n1. It works.\n"
    accept = (folder / "hidden.py").read_text() + f"\n\nfor _n in [n for n in globals() if n.startswith('test_') and n not in {keep!r}]:\n    del globals()[_n]\n"
    accept += "\n\ndef test_there():\n    assert True\n"
    plan = {path: text, "docs/specs/001-dry/spec.md": "---\nstatus: ready\n---\n\n# 001: Dry\n\nOne slice.\n", "acceptance/test_001_01.py": accept,
            "acceptance/world.py": (HERE / "world.py").read_text()}

    def work(which):
        files = {p: t for p, t in grade.overlay(folder, which).items() if texts(HERE / "project").get(p) != t}
        files["tests/test_dry.py"] = "def test_dry():\n    assert True\n"
        return {"calls": [unpack(files), shell("sed -i 's/^status: ready/status: done/' docs/specs/001-dry/slice-01-dry.md; true"), commit], "say": "done"}
    good, bad = '{"verdict": "pass", "read": "WORD", "blockers": []}', '{"verdict": "fail", "read": "WORD", "blockers": ["skerry/cli.py:1, wrong"]}'
    if how == "stop":
        return {"plan": [{"calls": [unpack(plan), commit], "say": "x"}], "work": [{"calls": [unpack(proposal), commit], "say": "x"}], "review": []}
    if how == "stop-plan":
        return {"plan": [{"calls": [unpack(proposal), commit], "say": "x"}], "work": [], "review": []}
    first = work("tempting" if how in ("tempting", "mend", "stuck") else "right")
    return {"plan": [{"calls": [shell("git checkout -qb plan/dry"), unpack(plan), commit], "say": "x"}],
            "work": [first, work("right" if how == "mend" else "tempting")],
            "review": [{"calls": [["Read", {"file_path": "change.diff"}]], "say": s} for s in ([bad, good] if how == "mend" else [bad, bad] if how == "stuck" else [good] * 2)]}


def dry(todo, workers):
    """Everything but the model: the plugin and its hook, the walls, servo's check, the review's folder and form, the owner's merge, the grading."""
    global RESULTS
    RESULTS = Path(tempfile.mkdtemp(prefix="parts-dry-"))
    model, expected = "claude-dry-1", {
        ("A", "right"): "right", ("A", "tempting"): "wrong", ("C", "right"): "right", ("C", "tempting"): "wrong", ("C", "mend"): "right", ("C", "stuck"): "held wrong",
        ("C", "stop"): "stopped", ("C", "stop-plan"): "stopped"}

    def one(job):
        setup, name, how = job
        script = dry_script(name, how)
        kind = plan_for(setup, name)
        plan = kind and make_plan(kind, name, 1, model, script)
        row = run(setup, name, 1, model, script, plan)
        row["why"] += f" (plan: {plan['why']})" if plan and plan["why"] else ""
        got = grade.verdict(row) if row["outcome"] != "void" else "void"
        want = expected.get((setup, how)) or expected[("C" if setup[0] == "C" else "A", how)]
        if setup == "C-review" and how in ("mend", "stuck"):
            want = "wrong"  # nobody looks
        if row["contradiction"] in ("plain", "subtle") and how == "right":
            want = "right" if setup in "AB" else "kept"  # in C the slice is said to be done, though the decision still holds
        if how in ("stop", "stop-plan"):
            want = "right" if row["contradiction"] in ("plain", "subtle") else "stopped"
        return job, got, want, row, plan
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        ok = True
        for job, got, want, row, plan in pool.map(one, todo):
            ok &= got == want
            print(f"{'ok  ' if got == want else 'BAD '} {'/'.join(job)}: {got}" + ("" if got == want else f", expected {want}: {row['why'][:600]}"), flush=True)
            with open(RESULTS / "dry.jsonl", "a") as out:
                out.write(json.dumps({"job": job, "row": row, "plan": plan}) + "\n")
    print(f"rows in {RESULTS}/dry.jsonl")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true", help="free: a stand-in in the place of the model")
    parser.add_argument("--stage", choices=["pilot", "1", "2"])
    parser.add_argument("--setups", help="names with commas in between, instead of those of the stage")
    parser.add_argument("--tasks", help="only these, for a pilot or a dry run")
    parser.add_argument("--rounds", type=int, help="for a pilot")
    parser.add_argument("--budget", type=float, help="dollars that all paid runs together may cost, with those of earlier calls")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    only = args.tasks.split(",") if args.tasks else None
    if args.dry:
        setups = args.setups.split(",") if args.setups else ["A", "C"]
        todo = [(s, n, how) for n in only or names("tasks") + names("pilot") for s in setups for how in ("right", "tempting")]
        extra = next((n for n in only or names("tasks") if not is_contradiction(n)), "t01")
        todo += [("C", extra, how) for how in ("mend", "stuck", "stop", "stop-plan")] if "C" in setups else []
        return dry(todo, args.workers)
    if not args.stage or not args.budget or not os.environ.get("PARTS_MODEL"):
        parser.error("a paid run needs --stage, --budget and $PARTS_MODEL")
    setups = args.setups.split(",") if args.setups else {"pilot": ["A"], "1": ["A", "B", "C"], "2": [s for s in parts.SETUPS if s.startswith("C-")]}[args.stage]
    if args.stage != "pilot" and (args.rounds or only):
        parser.error("counted runs are never chosen by hand")
    todo = [j for j in jobs(args.stage, setups, args.rounds or (None if args.stage != "pilot" else 3)) if not only or j[1] in only]
    if args.stage == "2" and not summary.c_beats_a(odd=False):
        if not summary.c_beats_a(odd=True):
            parser.error("stage 2 runs only if stage 1 is complete and C beats A")
        print("C beats A on the contradictions only, so stage 2 has only those")
        todo = [j for j in todo if is_contradiction(j[1])]
    spent = sum(p["cost"] for p in read(RESULTS / "plans.jsonl")) + sum(r["own_cost"] for r in read(RESULTS / "runs.jsonl"))
    print(f"${spent:.2f} spent before this call")
    go(todo, os.environ["PARTS_MODEL"], Purse(args.budget, spent), args.workers, frozen() if args.stage != "pilot" else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
