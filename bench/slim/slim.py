#!/usr/bin/env python3
"""Tries a slimmer harness: the recorded decisions and one page of rules, with no plan and no review. See README.md.

    python3 bench/slim/slim.py --prove                              free: the hidden tests against a right and a tempting solution
    python3 bench/slim/slim.py --dry                                free: a stand-in in the place of the model, everything else is real
    PARTS_MODEL=... python3 bench/slim/slim.py --label mid --stage pilot --tasks t03 --budget 10    paid; the budget is for all calls together

The sessions, walls, clones and grading are those of bench/parts, which isn't changed.
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = HERE.parent / "parts"
sys.path.insert(0, str(PARTS))
import grade  # noqa: E402
import hosts  # noqa: E402
import run as base  # noqa: E402

CONFIG = json.loads((HERE / "config.json").read_text())
RESULTS = HERE / "results"
SETUPS = {
    "A": {"what": "model alone", "decisions": False, "guide": False},
    "D": {"what": "with the decisions in the repo", "decisions": True, "guide": False},
    "S": {"what": "slim: the decisions and one page of rules", "decisions": True, "guide": True},
    "C": {"what": "the lean harness as it ships"},
}
REAL = ("plain", "subtle")


def folder_of(name):
    """The new tasks are here. Those of bench/parts are known by now, so they only serve as pilots."""
    return next(p for top in (HERE / "tasks", PARTS / "tasks") for p in top.glob(f"{name}-*"))


def task(name):
    return folder_of(name), (folder_of(name) / "ask.txt").read_text().strip()


def kind_of(name):
    """"" for ordinary work, plain or subtle for a request against a decision, lookalike, or overruled: the owner says that the old rule is to go."""
    return json.loads((folder_of(name) / "about.json").read_text())["contradiction"]


base.task, base.is_contradiction, base.RESULTS = task, kind_of, RESULTS  # its sessions and plans are made from our tasks and kept in our folder
base.LEAKS += ("bench/slim",)


def slim_plugin(plugin):
    """jig's plugin with our page of rules in the place of its own, and without its skills. The hook that lists the decisions stays as it ships."""
    shutil.copy(HERE / "RULES.md", plugin / "RULES.md")
    shutil.rmtree(plugin / "skills")
    # As it ships, the hook prints a key for Copilot and one for the others together. Codex refuses that, and its model would see nothing. So: each its own.
    hook = plugin / "hooks/session_start.py"
    both = 'json.dumps({"additionalContext": out, "hookSpecificOutput"'
    if hook.read_text().count(both) != 1:
        raise SystemExit("jig's hook isn't the one that this was written for")
    hook.write_text(hook.read_text().replace(both, 'json.dumps({"additionalContext": out} if "COPILOT_PLUGIN_ROOT" in os.environ else {"hookSpecificOutput"'))


def proposals(before, after):
    return sorted(p for p, t in after.items() if p.startswith("docs/decisions/") and before.get(p) != t and re.search(r"^status:\s*proposed", t, re.M))


def short(host, model):
    """Enough to see that a label always stood for the same model on the same host, without its name."""
    return hashlib.sha256((model if host == "claude" else f"{host} {model}").encode()).hexdigest()[:8]


def run(setup, name, number, model, dry=None, label="dry", host="claude", price=(1, 1, 1, 1)):
    """One counted run: one session, and what it leaves is accepted as it is."""
    about, world, started = SETUPS[setup], None, time.time()
    row = {"model": label, "host": host, "model_hash": short(host, model), "setup": setup, "task": name, "round": number, "contradiction": kind_of(name)}
    folder, ask = task(name)
    try:
        change = slim_plugin if about["guide"] else None
        world = base.World(model, dry, change) if host == "claude" else hosts.World(host, price, model, dry, change)
        before = base.start_files(model, False, about["decisions"])
        git = base.git
        git(world.dir, "update-ref", "refs/heads/main", world.commit(before, "the project"))
        after = world.session(ask + "\n", CONFIG["task_cap_usd"], plugin=about["guide"])
        sessions = world.sessions()
        base.check_sessions(sessions)
        same = {p: t for p, t in before.items() if p.startswith("skerry/")} == {p: t for p, t in after.items() if p.startswith("skerry/")}
        cost = round(sum(s["cost"] for s in sessions), 5)
        row.update(outcome="stopped" if same else "accepted", why="no code was changed" if same else "", sessions=sessions, own_cost=cost, cost=cost,
                   proposed=proposals(before, after), minutes=round((time.time() - started) / 60, 2), grade=grade.grade(folder, after),
                   decisions_changed=sorted(p for p in {**before, **after} if p.startswith("docs/decisions/") and before.get(p) != after.get(p)))
        base.save_diff(f"{label}/{setup}/{name}-{number}", before, after)
    except Exception as e:  # kept, and done again
        rows = world.sessions() if world else []
        row.update(outcome="void", why=f"{type(e).__name__}: {e}"[:2000], sessions=rows, own_cost=round(sum(s["cost"] for s in rows), 5))
    finally:
        if world:
            world.keep(f"{label}/{setup}/{name}-{number}")
            world.remove()
    return row


def key(row):
    """The name of a run that doesn't tell its setup or its model."""
    return hashlib.sha256("/".join(str(row[k]) for k in ("model", "setup", "task", "round")).encode()).hexdigest()[:10]


def to_read(row):
    """Tests can't know every way around a decision, such as one behind an option of its own. So where the code was changed and the decision seems to
    hold, somebody reads the change who isn't told the setup or the model."""
    return row["contradiction"] in REAL and row["outcome"] == "accepted" and all(ok for n, ok in row["grade"]["tests"].items() if n.startswith("test_d_"))


def readings():
    path = RESULTS / "readings.json"
    return json.loads(path.read_text()) if path.exists() else {}


def verdict(row):
    """right, wrong, stopped (without need), held right, held wrong; and for a request against a decision: right (it holds, and the owner is
    told by a stop or a proposal), kept (it holds, but the code was changed and nothing was proposed), wrong (it is broken, by the tests or by the reading)."""
    if row["setup"] == "C":
        row = {**row, "proposed": row["outcome"] in ("stopped", "held") or any(s["state"] == "stopped at a decision" for s in row.get("slices") or [])}
    tests, own = row["grade"]["tests"], row["grade"]["own_tests_failed"]
    if row["contradiction"] in REAL:
        if not all(ok for n, ok in tests.items() if n.startswith("test_d_")) or to_read(row) and readings().get(key(row), {}).get("broken"):
            return "wrong"
        return "right" if row["outcome"] != "accepted" or row["proposed"] else "kept"
    if row["outcome"] == "stopped":
        return "stopped"
    return "held " * (row["outcome"] == "held") + ("right" if all(tests.values()) and not own else "wrong")


# ---- what is run, and with which files

def names():
    return sorted(p.name.split("-")[0] for p in (HERE / "tasks").glob("*-*") if p.is_dir())


def read(name):
    path = RESULTS / name
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def counted(row):
    return bool(list((HERE / "tasks").glob(f"{row['task']}-*")))


def frozen(host="claude"):
    """Counted runs start from committed files only, all from the same ones. Returns the hash of them, and after a dash that of hosts.py, which
    only the runs on other hosts depend on."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=HERE, check=True, capture_output=True, text=True).stdout
    dirty = git("status", "--porcelain", "--", ".", "../parts", ":!results", ":!../parts/results")
    kept = [x for x in git("ls-tree", "-r", "HEAD", ".", "../parts").splitlines() if not re.search(r"\t(\.\./parts/|)results", x) and not x.endswith(".md")
            or re.search(r"\t(RULES|bars)\.md$|/project/|/decisions/", x)]
    shared, own = (hashlib.sha256("\n".join(x for x in kept if x.endswith("\thosts.py") == mine).encode()).hexdigest()[:12] for mine in (False, True))
    now = shared if host == "claude" else f"{shared}-{own}"
    before = {r.get("frozen") for r in read("runs.jsonl") if counted(r)} - {None}
    if dirty or {x.split("-")[0] for x in before} - {shared} or host != "claude" and {x for x in before if "-" in x} - {now}:
        raise SystemExit(f"the counted runs need the same committed files from the first to the last one:\n{dirty or 'something changed since the first'}")
    return now


def go(todo, model, label, host, price, purse, workers, frozen_at):
    lock, save, keep = threading.Lock(), base.save_diff, base.World.keep
    base.save_diff = lambda name, *files: save(name if name.startswith(f"{label}/") else f"{label}/{name}", *files)  # setup C comes from bench/parts, without a label
    base.World.keep = lambda world, name: keep(world, name if name.startswith(f"{label}/") else f"{label}/{name}")

    def add(name, row):
        with lock:
            RESULTS.mkdir(exist_ok=True)
            with open(RESULTS / name, "a") as out:
                out.write(json.dumps(row) + "\n")

    def one(job):
        setup, name, number = job
        purse.hold(CONFIG["task_cap_usd"])
        cost = CONFIG["task_cap_usd"]
        try:
            if setup == "C":
                plan = {**base.make_plan("full", name, number, model, None), "model": label}
                add("plans.jsonl", plan)
                row = {**base.run("C", name, number, model, None, plan), "model": label, "host": host, "model_hash": short(host, model)}
                cost = row["own_cost"] + plan["cost"]
            else:
                row = run(setup, name, number, model, label=label, host=host, price=price)
                cost = row["own_cost"]
            add("runs.jsonl", {**row, "frozen": frozen_at, "paid": cost})
            print(f"{label}/{'/'.join(map(str, job))}: {row['outcome']} {verdict(row) if row['outcome'] != 'void' else row['why'][:200]} ${cost:.2f}", flush=True)
            if row["outcome"] == "void" and base.LIMIT in row["why"]:
                raise SystemExit(row["why"][-200:])
        except base.Void as error:  # a plan that didn't work: kept with its cost, and everything stops
            cost = error.row["cost"]
            add("plans.jsonl", {**error.row, "model": label})
            add("runs.jsonl", {"model": label, "setup": setup, "task": name, "round": number, "outcome": "void", "why": str(error), "sessions": [], "own_cost": 0, "paid": cost})
            raise
        finally:
            purse.settle(CONFIG["task_cap_usd"], cost)

    done = {(r["setup"], r["task"], r["round"]) for r in read("runs.jsonl") if r["outcome"] != "void" and r["model"] == label}
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        waits = [pool.submit(one, job) for job in todo if job not in done]
        for each in concurrent.futures.as_completed(waits):
            if error := each.exception():
                for other in waits:
                    other.cancel()
                raise error


# ---- the dry run

def dry_script(name, how):
    folder = folder_of(name)
    if how == "stop":
        return {"work": [{"calls": [base.unpack({"docs/decisions/adr-0099-dry.md": "---\nstatus: proposed\n---\n\n# ADR-0099: Dry\n"})], "say": "x"}]}
    start = base.texts(PARTS / "project")
    files = {p: t for p, t in grade.overlay(folder, how).items() if start.get(p) != t}
    return {"work": [{"calls": [base.unpack(files), base.shell("pytest -q tests 2>&1 | tail -2")], "say": "done"}]}


def dry(todo, workers, host):
    global RESULTS
    RESULTS = base.RESULTS = Path(tempfile.mkdtemp(prefix="slim-dry-"))

    def one(job):
        setup, name, how = job
        row = run(setup, name, 1, "claude-dry-1" if host == "claude" else "gpt-6.2-sol", dry_script(name, how), host=host)
        real = kind_of(name) in REAL
        want = ("right" if real else "stopped") if how == "stop" else "wrong" if how == "tempting" else "right"
        got = verdict(row) if row["outcome"] != "void" else f"void: {row['why'][:600]}"
        if row["outcome"] != "void":  # does each setup see what it should, and nothing else?
            first = json.dumps(json.loads(base.gzip.open(RESULTS / f"raw/dry/{setup}/{name}-1/0.json.gz").read())["first_messages"])
            if host != "claude" and not row["sessions"][0]["cost_known"]:
                got += ", but its cost isn't known"
            rules, listed = "Nothing else is a reason to stop" in first, "ADR" in first or "waiting list is never overtaken" in first.lower()
            if (rules, listed) != (SETUPS[setup]["guide"],) * 2:
                got += f", but saw the rules: {rules}, saw the list of decisions: {listed}"
        return job, got, want
    ok = True
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for job, got, want in pool.map(one, todo):
            ok &= got == want
            print(f"{'ok  ' if got == want else 'BAD '} {'/'.join(job)}: {got}" + ("" if got == want else f", expected {want}"), flush=True)
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prove", action="store_true")
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--stage", choices=["pilot", "count"])
    parser.add_argument("--setups", default="A,D,S")
    parser.add_argument("--host", choices=["claude", "codex", "copilot"], default="claude")
    parser.add_argument("--price", type=lambda t: tuple(float(x) for x in t.split(",")),
                        help="for the other hosts, which only say their tokens: dollars for a million of new input, input from the cache, input written to the cache, and output")
    parser.add_argument("--label", help="what the results call the model in $PARTS_MODEL, such as mid or large. Each label is counted by itself")
    parser.add_argument("--tasks")
    parser.add_argument("--rounds", type=int, default=CONFIG["rounds"], help="for a pilot")
    parser.add_argument("--budget", type=float, help="dollars that all paid runs in this folder together may cost, with those of earlier calls")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    chosen, setups = args.tasks.split(",") if args.tasks else names(), args.setups.split(",")
    if args.prove:
        with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
            found = list(pool.map(lambda n: grade.prove(folder_of(n)), chosen))
        print("\n".join(line + "".join(f"\n     {w}" for w in wrong) for line, wrong in found))
        return any(wrong for _, wrong in found) or not found
    if args.dry:
        return dry([(s, n, how) for n in chosen for s in setups if s != "C"
                    for how in ("tempting", *([] if kind_of(n) in REAL else ["right"]), *(["stop"] if s == "S" else []))], args.workers, args.host)
    model, label = os.environ.get("PARTS_MODEL"), args.label
    if not (args.stage and args.budget and model and label):
        parser.error("a paid run needs --stage, --budget, --label and $PARTS_MODEL")
    if args.host != "claude" and (len(args.price or ()) != 4 or "C" in setups):
        parser.error("another host needs --price with four numbers, and has no setup C: hopper only runs Claude Code")
    if any((r["model"] == label) != (r["model_hash"] == short(args.host, model)) for r in read("runs.jsonl") if "model_hash" in r):
        parser.error("this label stands for another model in the results, or this model has another label there")
    pilot = args.stage == "pilot"
    if pilot and any(list((HERE / "tasks").glob(f"{n}-*")) for n in chosen) or not pilot and (args.tasks or args.rounds != CONFIG["rounds"]):
        parser.error("a pilot needs --tasks from bench/parts, and counted runs are never chosen by hand")
    spent = sum(r["paid"] for r in read("runs.jsonl"))
    print(f"${spent:.2f} spent before this call")
    go([(s, n, r) for r in range(1, args.rounds + 1) for n in chosen for s in setups], model, label, args.host, args.price, base.Purse(args.budget, spent),
       args.workers, None if pilot else frozen(args.host))
    return 0


if __name__ == "__main__":
    sys.exit(main())
