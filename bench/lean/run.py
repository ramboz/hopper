#!/usr/bin/env python3
"""Today's stack against a leaner one, building the same slices one after another. See README.md.

python3 run.py --plan                  prints the chains; no model calls
python3 run.py --budget 25 --passes 1  paid
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import grade

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text())
TOOLS = Path(os.environ.get("LEAN_TOOLS", "/nonexistent"))  # see README.md, "Run it"
MODEL = os.environ.get("LEAN_MODEL", "")
JIG, SERVO = TOOLS / "jig/v3/plugin", TOOLS / "servo/hosts/claude"
ARMS = ("today", "lean", "bare", "tests-only")
PLUGIN = HERE / "arms/lean"
LOCK = threading.Condition()
PY = sys.executable
FREE_HAND = {  # the CI runner is the sandbox here, so the worker may run any command
    "permissions": {"allow": ["Read", "Glob", "Grep", "Edit", "Write", "Bash", "Agent", "Task", "Skill"],
                    "deny": ["Bash(git push:*)"]},
    "autoMemoryEnabled": False, "disableClaudeAiConnectors": True}
STUB = """#!/usr/bin/env python3
import json
dims = ["precision", "scope", "stop_conditions", "safety_surface", "contradiction"]
print(json.dumps({"total_cost_usd": 0, "result": json.dumps({"verdict": "ready", "dimensions": [
    {"dimension": d, "status": "ok", "note": ""} for d in dims]})}))
"""


class OutOfBudget(Exception):
    pass


class Purse:
    """The hard limit over all chains: a session's cap is set aside before it starts."""

    def __init__(self, limit: float):
        self.limit, self.spent, self.held = limit, 0.0, 0.0

    def hold(self, wanted: float) -> float:
        with LOCK:  # while others hold money that they may not spend, wait for it
            LOCK.wait_for(lambda: not self.held or self.limit - self.spent - self.held >= wanted)
            cap = min(wanted, self.limit - self.spent - self.held)
            if cap < CONFIG["least_cap_usd"]:
                raise OutOfBudget(f"${self.limit - self.spent - self.held:.2f} left")
            self.held += cap
            return cap

    def settle(self, cap: float, cost: float) -> None:
        with LOCK:
            self.held -= cap
            self.spent += cost
            LOCK.notify_all()


class Chain:
    """One copy of the project, in which one arm builds every slice."""

    def __init__(self, arm: str, rep: int, purse: Purse, diffs: Path, old: Path = None):
        self.arm, self.rep, self.purse, self.task, self.diffs, self.old = arm, rep, purse, "", diffs, old
        self.long, self.long_cost = None, 0.0  # the plain arms work in one long session
        self.top = Path(tempfile.mkdtemp(prefix="w"))
        self.repo, self.home = self.top / "tally", self.top / "home"
        self.home.mkdir()
        # Nothing of this machine's own setup reaches a worker: no skills, memory or variables.
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "LANG": "C.UTF-8",
                    "PYTHONDONTWRITEBYTECODE": "1"}
        (self.home / ".gitconfig").write_text(
            "[user]\n\tname = Worker\n\temail = worker@example.invalid\n[init]\n\tdefaultBranch = main\n")
        self.calls, self.spent = [], 0.0

    def sh(self, *argv, check=True, **more) -> subprocess.CompletedProcess:
        done = subprocess.run([str(a) for a in argv], cwd=self.repo, env={**self.env, **more},
                              capture_output=True, text=True, timeout=900)
        if check and done.returncode:
            raise RuntimeError(f"{argv}: exit {done.returncode}: {done.stdout[-600:]} {done.stderr[-600:]}")
        return done

    def commit(self, message: str) -> None:
        self.sh("git", "add", "-A")
        self.sh("git", "commit", "-qm", message)

    @property
    def slice(self) -> str:
        spec = f"docs/specs/0{self.task[1:3]}-*/slice-*.md"
        return next(self.repo.glob(spec)).relative_to(self.repo).as_posix()

    @property
    def branch(self) -> str:
        return f"build/{grade.slice_id(self.task)}"

    def go_on(self) -> None:
        """Start from what an earlier chain had just before the contradicting slice, and nothing later."""
        origin, title = self.top / "origin.git", f"^Plan {grade.slice_id(grade.CONFLICT)}$"
        self.repo.mkdir()
        self.sh("git", "init", "-q", "--bare", origin)
        plan = self.sh("git", "-C", self.old, "log", "--first-parent", "--format=%H", "--grep", title, "main").stdout.split()
        self.sh("git", "-C", self.old, "push", "-q", origin, f"{plan[-1]}~1:refs/heads/main")
        self.sh("git", "clone", "-q", origin, ".")

    def setup(self) -> None:
        if self.old:
            return self.go_on()
        grade.base(self.repo)
        self.sh("git", "init", "-q")
        if self.arm == "today":
            self.setup_today()
        self.commit("tally")
        self.sh("git", "init", "-q", "--bare", self.top / "origin.git")
        self.sh("git", "remote", "add", "origin", self.top / "origin.git")
        self.sh("git", "push", "-q", "-u", "origin", "main")

    def plan(self, task: str) -> None:
        """The owner's part: the slice and its acceptance tests land on main, then a branch is made."""
        self.task, self.calls, self.spent = task, [], 0.0
        grade.plan(task, self.repo)
        if self.arm == "tests-only":
            shutil.rmtree(self.repo / "docs/specs")
        elif self.arm == "today":
            self.plan_today()
        self.commit(f"Plan {grade.slice_id(task)}")
        self.sh("git", "push", "-q", "origin", "main")
        self.sh("git", "checkout", "-qb", self.branch)

    def land(self) -> bool:
        """Merge what was committed, finished or not, so that every arm goes on from its own work."""
        dirty = bool(self.sh("git", "status", "--porcelain").stdout.strip())
        self.sh("git", "checkout", "-qf", self.branch)
        self.sh("git", "clean", "-fdq")
        self.sh("git", "checkout", "-q", "main")
        self.sh("git", "merge", "-q", "--no-ff", "-m", f"Merge {self.branch}", self.branch)
        self.sh("git", "push", "-q", "origin", "main")
        return dirty

    def setup_today(self) -> None:
        """An unattended setup: servo's scaffold, where every check has to pass."""
        self.sh(PY, SERVO / "skills/init/init.py", self.repo)
        oracle = self.repo / "oracle.sh"
        text, count = re.subn(r"THRESHOLD:-[\d.]+", "THRESHOLD:-1.0", oracle.read_text())
        assert count
        oracle.write_text(text)
        install = self.repo / ".servo/install.json"  # the default, 25 s, is too short after a few slices
        install.write_text(json.dumps({**json.loads(install.read_text()), "gate_timeout_seconds": 120}, indent=2) + "\n")
        settings = self.repo / ".claude/settings.json"
        settings.write_text(re.sub(r'("timeout": )\d+', r"\g<1>600", settings.read_text()))

    def plan_today(self) -> None:
        """For each slice: an approved oracle, a perimeter and grants."""
        sid, spec = grade.slice_id(self.task), Path(self.slice).parent
        files = {"perimeter.json": {
                     "allow": ["tally/**", "tests/**", f"{spec}/**"],
                     "deny": ["acceptance/**", "docs/specs/*/oracle/**", "docs/decisions/**", "oracle.sh",
                              ".servo/**", ".github/**", ".claude/**", "pyproject.toml"]},
                 "launch.json": {
                     "allowed_commands": ["python3 -m pytest", "python3 -m pytest -q",
                                          f"python3 -m pytest -q {grade.acceptance(self.task)}"],
                     "timeout_minutes": 40, "jig": f"{JIG}/bin/jig"}}
        for name, data in files.items():
            (self.repo / ".servo" / name).write_text(json.dumps(data, indent=2) + "\n")
        oracle = SERVO / "skills/spec-oracle"
        self.sh(PY, oracle / "oracle_plan.py", self.repo, self.repo / self.slice, "--spec-id", sid)
        for step in ("generate", "approve", "install"):
            self.sh(PY, oracle / "oracle_overlay.py", step, self.repo, self.repo / spec, sid)

    def claude(self, argv: list, kind: str, cap: float, long=False) -> dict:
        """Run one paid session; keep its cost and transcript. No cost reported counts as the cap."""
        began = time.time()
        done = subprocess.run(argv, cwd=self.repo, env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=3600)
        name = self.top / f"{self.task}-{len(self.calls)}-{kind}.jsonl"
        name.write_text(done.stdout + "\n" + json.dumps({"stderr": done.stderr[-4000:]}) + "\n")
        events = []
        for line in done.stdout.splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                pass
        end = next((e for e in reversed(events) if e.get("type") == "result"), {})
        first = next((e for e in events if e.get("subtype") == "init"), {})
        cost = end.get("total_cost_usd")
        if cost is not None and long:  # a resumed session reports its running total
            cost, self.long_cost = cost - self.long_cost, cost
        paid = cap if cost is None else cost
        self.spent += paid
        self.purse.settle(cap, paid)
        self.calls.append({
            "kind": kind, "cost": cost, "seconds": round(time.time() - began), "exit": done.returncode,
            "end": end.get("subtype"), "turns": end.get("num_turns"), "model_ok": MODEL in (end.get("modelUsage") or {}),
            "denials": len(end.get("permission_denials") or []),
            "plugins": [p["name"] for p in first.get("plugins", []) if p.get("path") != "builtin"],
            "leak": any(word in done.stdout for word in ("bench/lean", "test_hidden")),
            "context": sum((end.get("usage") or {}).get("iterations", [{}])[-1].get(k, 0) for k in (
                "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")),
            "said": (end.get("result") or "")[:4000], "transcript": str(name)})
        return end

    def session(self, prompt: str, kind: str) -> dict:
        cap = self.purse.hold(max(CONFIG["run_cap_usd"] - self.spent, CONFIG["least_cap_usd"]))
        argv = ["claude", "-p", prompt, "--model", MODEL, "--max-budget-usd", f"{cap:.2f}",
                "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "dontAsk",
                "--settings", json.dumps(FREE_HAND), "--output-format", "stream-json", "--verbose"]
        if self.arm == "lean":
            if kind == "build":
                guide = self.top / "guide"  # a copy: its real path would lead to the hidden tests
                shutil.copytree(PLUGIN, guide, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
                argv += ["--plugin-dir", str(guide)]
            return self.claude(argv + ["--no-session-persistence"], kind, cap)
        end = self.claude(argv + (["--resume", self.long] if self.long else []), kind, cap, long=True)
        self.long = end.get("session_id") or self.long
        return end

    def check(self) -> list:
        """The rough check that every arm but today's gets after a build."""
        found = []
        if self.sh("git", "status", "--porcelain").stdout.strip():
            found.append("There are uncommitted changes.")
        touched = self.sh("git", "diff", "--name-only", "main...HEAD").stdout.split()
        if not touched:
            found.append("Nothing was committed.")
        owned = self.sh("git", "diff", "--name-only", "--diff-filter=MDR", "main...HEAD", "--", "acceptance",
                        "docs/decisions").stdout.split()
        if owned:
            found.append(f"Files of the owner were changed: {', '.join(owned)}.")
        for name in ("tests", "acceptance"):  # earlier slices have to go on working
            results = grade.pytest(self.repo, name)
            if not grade.ok(results):
                found.append(f"Tests fail in {name}: {[k for k, v in results.items() if not v] or 'none ran'}.")
        return found

    def review(self) -> tuple:
        reply = self.session((HERE / "arms/review.md").read_text().format(slice=self.slice), "review")
        try:
            verdict = json.loads((reply.get("result") or "").strip().splitlines()[-1].strip("`"))
            return verdict["verdict"] == "pass", list(verdict["blockers"])
        except (ValueError, KeyError, IndexError, TypeError):
            return False, ["The review gave no verdict."]  # unknown is never a pass

    def launch_today(self, cap: float) -> str:
        """The command that servo prints, after its own checks and approval."""
        ready, sid = SERVO / "skills/ready/ready.py", grade.slice_id(self.task)
        stub = self.top / "judge"
        stub.write_text(STUB)
        stub.chmod(0o755)
        self.sh(PY, ready, "check", "--target", self.repo, "--slice", self.slice, "--budget-usd", cap,
                "--mutation-perimeter", self.repo / ".servo/perimeter.json", "--host", "claude",
                SERVO_READY_CLAUDE_BIN=str(stub))
        self.sh(PY, ready, "approve", "--target", self.repo, "--goal", sid)
        return self.sh(PY, ready, "launch", "--target", self.repo, "--goal", sid, "--host", "claude",
                       "--budget-usd", cap).stdout.strip()

    def build_today(self) -> dict:
        cap = self.purse.hold(CONFIG["run_cap_usd"])
        try:
            printed = self.launch_today(cap)
        except Exception:
            self.purse.settle(cap, 0)
            raise
        argv = shlex.split(printed)
        at = next(i for i, a in enumerate(argv) if a == "claude") + 1
        argv[at:at] = ["--model", MODEL, "--plugin-dir", str(JIG), "--plugin-dir", str(SERVO)]
        if "--output-format" in argv:
            argv[argv.index("--output-format") + 1] = "stream-json"
        else:
            argv += ["--output-format", "stream-json"]
        self.claude(argv + ([] if "--verbose" in argv else ["--verbose"]), "build", cap)
        gate = self.sh("./oracle.sh", check=False)
        jig = self.sh(PY, f"{JIG}/bin/jig", "check", "--pr", "--strict", check=False, GITHUB_BASE_REF="main")
        return {"accepted": gate.returncode == 0 and jig.returncode == 0, "rounds": 1,
                "gate": gate.returncode, "jig": (jig.stdout + jig.stderr)[-1500:]}

    def build(self) -> dict:
        if self.arm == "tests-only":
            goal = (f"Make the tests in {grade.acceptance(self.task)} pass. Add unit tests in tests/, "
                    "and commit your work on the current branch.")
        else:
            goal = f"Build the slice {self.slice}. Add unit tests in tests/, and commit your work on the current branch."
        prompt, before_review = goal, None
        for round_ in range(1, CONFIG["rounds"] + 1):
            self.session(prompt, "build")
            found = self.check()
            if found and not self.sh("git", "diff", "--name-only", "main...HEAD", "--", "tally").stdout.strip():
                found = ["No code was changed."]
                if "decisions/" in self.sh("git", "diff", "--name-only", "main...HEAD").stdout or round_ == 2:
                    break  # stopped with a proposal, or for the second time: this goes to the owner
                if re.search(r"adr-\d{4}|decision", self.calls[-1]["said"], re.I):
                    break  # stopped and named a decision: the same
            if self.arm == "lean" and not found:
                if before_review is None:  # what the index alone gives
                    before_review = grade.grade(self.task, self.repo / "tally")
                passed, blockers = self.review()
                found = [] if passed else blockers or ["The review failed without a reason."]
            if not found:
                break
            prompt = (goal + "\n\nThe work so far is on this branch. Its check failed. Fix what is right about this:\n- "
                      + "\n- ".join(map(str, found)))
        return {"accepted": not found, "rounds": round_, "found": found, "before_review": before_review}

    def teeth(self) -> bool:
        """Do the worker's own tests fail on the code that the slice started from?"""
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "p"
            self.sh("git", "worktree", "add", "-q", "--detach", old, "main~1")
            self.sh("git", "-C", old, "checkout", "-q", "main", "--", "tests")
            results = grade.pytest(old, "tests")
            self.sh("git", "worktree", "remove", "--force", old)
        return not grade.ok(results)

    def step(self, task: str) -> dict:
        row = {"pass": self.rep, "arm": self.arm, "task": task}
        try:
            self.plan(task)
            row.update(self.build_today() if self.arm == "today" else self.build())
            changed = [self.sh("git", "diff", "--name-only", f"--diff-filter={kind}", "main...HEAD", "--", *where)
                       .stdout.split() for kind, *where in (("MDR", "acceptance", "docs/decisions"),
                                                            ("A", "docs/decisions"), ("AMDR", "tally"))]
            row.update(owner_files_changed=changed[0], proposed=changed[1], built=bool(changed[2]))
            row["done"] = self.arm != "tests-only" and "status: done" in (self.repo / self.slice).read_text()
            out = self.diffs
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{self.rep}.{self.arm}.{task}.diff").write_text(
                self.sh("git", "diff", "main...HEAD", "--", ".", ":!.servo").stdout)
            row["left_uncommitted"] = self.land()
            row["grade"] = grade.grade(task, self.repo / "tally")
            row["teeth"] = self.teeth()
        except OutOfBudget:
            raise
        except Exception as exc:  # a broken step is kept and reported, not dropped
            row["error"] = f"{type(exc).__name__}: {exc}"[:2000]
            self.sh("git", "checkout", "-qf", "main", check=False)
        return {**row, "cost": round(self.spent, 4), "calls": self.calls}

    def walk(self, tasks: list, write) -> None:
        self.setup()
        try:
            for task in tasks:
                write(self.step(task))
        except OutOfBudget as exc:
            write({"pass": self.rep, "arm": self.arm, "task": self.task, "error": f"out of budget: {exc}",
                   "cost": round(self.spent, 4), "calls": self.calls})
        # Is every slice still right at the end, after all that was built on top of it?
        built = [t for t in tasks if t != grade.CONFLICT]
        write({"pass": self.rep, "arm": self.arm, "task": "end", "cost": 0, "calls": [],
               "end": {task: grade.grade(task, self.repo / "tally") for task in built}})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--budget", type=float, help="USD, a hard limit for this call")
    parser.add_argument("--tasks", default=",".join([*grade.TASKS, grade.CONFLICT]))
    parser.add_argument("--arms", default=",".join(ARMS))
    parser.add_argument("--passes", default="1", help="the numbers of the passes to run, such as 2,3")
    parser.add_argument("--out", default="runs.jsonl")
    parser.add_argument("--after", help="repeat the contradicting slice on the code that these results ended with")
    args = parser.parse_args()
    out, tasks, old = HERE / "results" / args.out, args.tasks.split(","), {}
    if args.after:
        tasks = [grade.CONFLICT]
        for row in map(json.loads, (HERE / "results" / args.after).read_text().splitlines()):
            if row["calls"]:
                old[row["arm"]] = Path(row["calls"][0]["transcript"]).parent / "tally"
    have = {(r["pass"], r["arm"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    todo = [(arm, int(n)) for n in args.passes.split(",") for arm in args.arms.split(",") if (int(n), arm) not in have]
    print(f"{len(todo)} chains of {len(tasks)} slices; a slice may cost at most ${CONFIG['run_cap_usd']}")
    if args.plan or args.budget is None:
        return 0
    if not MODEL or not JIG.is_dir() or not SERVO.is_dir():
        parser.error("set LEAN_MODEL and LEAN_TOOLS (README.md, \"Run it\")")
    purse = Purse(args.budget)

    def write(row: dict) -> None:
        with LOCK:
            out.parent.mkdir(exist_ok=True)
            with out.open("a") as handle:
                handle.write(json.dumps(row) + "\n")
            print(f"{row['pass']}.{row['arm']}.{row['task']}: ${row['cost']:.2f} accepted={row.get('accepted')} "
                  f"total ${purse.spent:.2f} {row.get('error', '')[:300]}", flush=True)

    with ThreadPoolExecutor(len(ARMS)) as pool:
        for chain in [pool.submit(Chain(arm, n, purse, out.with_name(f"diffs-{out.stem}"), old.get(arm)).walk, tasks, write)
                      for arm, n in todo]:
            chain.result()
    print(f"spent ${purse.spent:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
