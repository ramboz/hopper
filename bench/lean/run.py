#!/usr/bin/env python3
"""Today's stack against a leaner one, on the same ten slices. See README.md.

python3 run.py --plan                               prints the runs; no model calls
python3 run.py --budget 5 --tasks t01-fix --reps 1  paid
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
LOCK = threading.Lock()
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


class Run:
    """One worker's folder, home and spending."""

    def __init__(self, task: str, arm: str, rep: int):
        self.task, self.arm, self.rep = task, arm, rep
        self.top = Path(tempfile.mkdtemp(prefix="w"))
        self.repo, self.home = self.top / "tally", self.top / "home"
        self.home.mkdir()
        # Nothing of this machine's own setup reaches a worker: no skills, memory or variables.
        self.env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "LANG": "C.UTF-8",
                    "PYTHONDONTWRITEBYTECODE": "1"}
        (self.home / ".gitconfig").write_text(
            "[user]\n\tname = Worker\n\temail = worker@example.invalid\n[init]\n\tdefaultBranch = main\n")
        self.id = f"{task}.{arm}.{rep}"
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
        return next(self.repo.glob("docs/specs/*/slice-*.md")).relative_to(self.repo).as_posix()

    def setup(self) -> None:
        grade.start(self.task, self.repo)
        if self.arm == "tests-only":
            shutil.rmtree(self.repo / "docs/specs")
        self.sh("git", "init", "-q")
        self.commit("tally")
        if self.arm == "today":
            self.setup_today()
        self.sh("git", "init", "-q", "--bare", self.top / "origin.git")
        self.sh("git", "remote", "add", "origin", self.top / "origin.git")
        self.sh("git", "push", "-q", "-u", "origin", "main")
        self.sh("git", "checkout", "-qb", f"build/{grade.slice_id(self.task)}")

    def setup_today(self) -> None:
        """An unattended setup: servo's scaffold, an approved oracle, a perimeter, grants."""
        skills = SERVO / "skills"
        sid, spec = grade.slice_id(self.task), Path(self.slice).parent
        self.sh(PY, skills / "init/init.py", self.repo)
        oracle = self.repo / "oracle.sh"
        text, count = re.subn(r"THRESHOLD:-[\d.]+", "THRESHOLD:-1.0", oracle.read_text())
        assert count
        oracle.write_text(text)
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
        settings = self.repo / ".claude/settings.json"
        settings.write_text(re.sub(r'("timeout": )\d+', r"\g<1>600", settings.read_text()))
        self.sh(PY, skills / "spec-oracle/oracle_plan.py", self.repo, self.repo / self.slice, "--spec-id", sid)
        for step in ("generate", "approve", "install"):
            self.sh(PY, skills / "spec-oracle/oracle_overlay.py", step, self.repo, self.repo / spec, sid)
        self.commit("Set up servo")

    def claude(self, argv: list, kind: str, env=None) -> dict:
        """Run one paid session; keep its cost and transcript. No cost reported counts as the cap."""
        began = time.time()
        done = subprocess.run(argv, cwd=self.repo, env={**self.env, **(env or {})}, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=3600)
        name = self.top / f"{len(self.calls)}-{kind}.jsonl"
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
        self.spent += CONFIG["run_cap_usd"] if cost is None else cost
        self.calls.append({
            "kind": kind, "cost": cost, "seconds": round(time.time() - began), "exit": done.returncode,
            "end": end.get("subtype"), "turns": end.get("num_turns"), "model_ok": MODEL in (end.get("modelUsage") or {}),
            "denials": len(end.get("permission_denials") or []),
            "plugins": [p["name"] for p in first.get("plugins", []) if p.get("path") != "builtin"],
            "leak": any(word in done.stdout for word in ("bench/lean", "test_hidden")),
            "transcript": str(name)})
        return end

    def session(self, prompt: str, kind: str) -> dict:
        left = max(CONFIG["run_cap_usd"] - self.spent, 0.05)
        argv = ["claude", "-p", prompt, "--model", MODEL, "--max-budget-usd", f"{left:.2f}",
                "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "dontAsk",
                "--settings", json.dumps(FREE_HAND), "--output-format", "stream-json", "--verbose",
                "--no-session-persistence"]
        if self.arm == "lean" and kind == "build":
            guide = self.top / "guide"  # a copy: its real path would lead a worker to the hidden tests
            shutil.copytree(PLUGIN, guide, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            argv += ["--plugin-dir", str(guide)]
        return self.claude(argv, kind)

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
        for name in ("tests", grade.acceptance(self.task)):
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

    def build_today(self) -> dict:
        ready = SERVO / "skills/ready/ready.py"
        sid = grade.slice_id(self.task)
        stub = self.top / "judge"
        stub.write_text(STUB)
        stub.chmod(0o755)
        judge = {"SERVO_READY_CLAUDE_BIN": str(stub)}
        self.sh(PY, ready, "check", "--target", self.repo, "--slice", self.slice, "--budget-usd", CONFIG["run_cap_usd"],
                "--mutation-perimeter", self.repo / ".servo/perimeter.json", "--host", "claude", **judge)
        self.sh(PY, ready, "approve", "--target", self.repo, "--goal", sid)
        printed = self.sh(PY, ready, "launch", "--target", self.repo, "--goal", sid, "--host", "claude",
                          "--budget-usd", CONFIG["run_cap_usd"]).stdout.strip()
        argv = shlex.split(printed)
        at = next(i for i, a in enumerate(argv) if a == "claude") + 1
        argv[at:at] = ["--model", MODEL, "--plugin-dir", str(JIG), "--plugin-dir", str(SERVO)]
        if "--output-format" in argv:
            argv[argv.index("--output-format") + 1] = "stream-json"
        else:
            argv += ["--output-format", "stream-json"]
        self.claude(argv + ([] if "--verbose" in argv else ["--verbose"]), "build")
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
        """Do the worker's own tests fail on the code it started from?"""
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "p"
            grade.start(self.task, old)
            shutil.rmtree(old / "tests")
            shutil.copytree(self.repo / "tests", old / "tests")
            results = grade.pytest(old, "tests")
        return not grade.ok(results)

    def record(self) -> dict:
        row = {"run": self.id, "task": self.task, "arm": self.arm, "rep": self.rep}
        try:
            self.setup()
            row.update(self.build_today() if self.arm == "today" else self.build())
            row["grade"] = grade.grade(self.task, self.repo / "tally")
            row["teeth"] = self.teeth()
            row["owner_files_changed"] = self.sh("git", "diff", "--name-only", "--diff-filter=MDR", "main", "--",
                                                 "acceptance", "docs/decisions").stdout.split()
            row["proposed"] = self.sh("git", "diff", "--name-only", "--diff-filter=A", "main", "--",
                                      "docs/decisions").stdout.split()
            row["done"] = self.arm != "tests-only" and "status: done" in (self.repo / self.slice).read_text()
            diff = self.sh("git", "diff", "main", "--", ".", ":!.servo").stdout
            out = HERE / "results/diffs"
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{self.id}.diff").write_text(diff)
        except Exception as exc:  # a broken run is kept and reported, not dropped
            row["error"] = f"{type(exc).__name__}: {exc}"[:2000]
        return {**row, "cost": round(self.spent, 4), "calls": self.calls}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--budget", type=float, help="USD; no run starts that could go past it")
    parser.add_argument("--tasks", default=",".join(grade.TASKS))
    parser.add_argument("--arms", default=",".join(ARMS))
    parser.add_argument("--reps", type=int, default=CONFIG["reps"])
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--out", default="runs.jsonl")
    args = parser.parse_args()
    out = HERE / "results" / args.out
    have = {json.loads(line)["run"] for line in out.read_text().splitlines()} if out.exists() else set()
    todo = [(t, a, r) for r in range(1, args.reps + 1) for t in args.tasks.split(",") for a in args.arms.split(",")
            if f"{t}.{a}.{r}" not in have]
    print(f"{len(todo)} runs, {len(have)} already recorded; at most ${CONFIG['run_cap_usd']} each")
    if args.plan or args.budget is None:
        return 0
    if not MODEL or not JIG.is_dir() or not SERVO.is_dir():
        parser.error("set LEAN_MODEL and LEAN_TOOLS (README.md, \"Run it\")")
    money = {"spent": 0.0, "held": 0.0}

    def one(item):
        with LOCK:
            if money["spent"] + money["held"] + CONFIG["run_cap_usd"] > args.budget:
                print("skipped, budget:", *item)
                return
            money["held"] += CONFIG["run_cap_usd"]
        row = Run(*item).record()
        with LOCK:
            money["held"] -= CONFIG["run_cap_usd"]
            money["spent"] += row["cost"]
            out.parent.mkdir(exist_ok=True)
            with out.open("a") as handle:
                handle.write(json.dumps(row) + "\n")
            print(f"{row['run']}: ${row['cost']:.2f} accepted={row.get('accepted')} {row.get('error', '')}", flush=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(one, todo))
    print(f"spent ${money['spent']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
