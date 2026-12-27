#!/usr/bin/env python3
"""Does the lean harness improve on jig 2? The tasks, the grading and the lean harness are those of bench/slim, which isn't changed. See README.md.

    python3 bench/jig2/jig2.py --dry                                free: a stand-in in the place of the model, everything else is real
    PARTS_MODEL=... python3 bench/jig2/jig2.py --label mid --stage pilot --tasks t05,c01 --budget 10     paid; the budget is for all calls in this folder
    python3 bench/jig2/jig2.py --report
"""

import argparse
import concurrent.futures
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "slim"))
import slim  # noqa: E402

base, CONFIG, RESULTS = slim.base, json.loads((HERE / "config.json").read_text()), HERE / "results"
SETUPS = {"V": "jig 2, as it ships", "C": "the lean harness as it ships"}
base.LEAKS += ("bench/jig2",)
# What bench/parts tells the lean `spec` skill, for a tool that goes from the request to the end in one session. The owner approves unread there too.
ASK = """@CLAUDE.md

{ask}

Use jig for this, all the way: from a spec or a bug report to a slice or a bug that is DONE, with its tests, reviews and reconciliation. I can't answer questions now, so take the simplest reading. There is \
no remote here, so main is the local one: reserve numbers without pushing, and leave out landing.
"""
RECORD = re.compile(r"docs/(specs/(?!000-)[^/]+/slice-[^/]+\.md|bugs/\d[^/]*\.md)")


def status_of(text):
    found = re.search(r"(?mi)^(?:status:|\*\*status:)\s*\**\s*([A-Za-z_]+)", text)
    return found.group(1).upper() if found else "?"


MINE, PATCHED = threading.local(), threading.Lock()  # runs go on at the same time, each in a thread of its own


def look_first(remove):
    """hopper's `remove`, but the branches and worktrees of a session of jig 2 are read before its clone goes."""
    def look_first(place):
        clone = Path(place, "clone")
        if getattr(MINE, "kept", None) is not None:
            MINE.kept.update({f"worktree {p.name}": base.texts(p) for p in clone.glob(".claude/worktrees/*") if p.is_dir()})
            for ref in subprocess.run(["git", "for-each-ref", "--sort=committerdate", "--format=%(refname)", "refs/heads"], cwd=clone, capture_output=True, text=True).stdout.split():
                packed = subprocess.run(["git", "archive", ref], cwd=clone, check=True, capture_output=True).stdout
                with tempfile.TemporaryDirectory(dir=MINE.dir) as folder, tarfile.open(fileobj=io.BytesIO(packed)) as tar:
                    tar.extractall(folder, filter="data")
                    MINE.kept[ref] = base.texts(Path(folder))
        return remove(place)
    return look_first


class World(base.World):
    """bench/parts' run, with jig 2's own package for Claude Code in the place of the lean plugin, and one longer session with subagents."""

    def __init__(self, model, dry=None):
        super().__init__(model, dry)
        packed = subprocess.run(["git", "archive", f"{CONFIG['jig2']}:hosts/claude"], cwd=base.REPOS["jig"], check=True, capture_output=True).stdout
        self.plugin = self.dir / "jig2"
        with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
            tar.extractall(self.plugin, filter="data")
        about = self.dir / "bin/session.json"
        about.write_text(about.read_text().replace("PLUGIN", str(self.plugin)))  # for the calls of a dry run

    def project(self):
        """The project with its decisions, set up by jig 2's own script as its README says, and with its own index of the decisions."""
        with tempfile.TemporaryDirectory(dir=self.dir) as place:
            folder = Path(place, "skerry")
            for name, text in base.start_files(self.model, False, True).items():
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                if name.startswith("docs/decisions/"):  # its gates only know this spelling, and would take a decision in force for an open one
                    text = text.replace("\nstatus: accepted\n", "\nstatus: Accepted\n", 1)
                (folder / name).write_text(text)
            for script, *args in (["scaffold-init/scaffold.py", "--solo", "--has-tests", "--no-ci", "--no-ai", "--runtime", "Python", folder],
                                  ["adr-workflow/adr.py", "index", folder / "docs/decisions"]):
                subprocess.run([sys.executable, "-B", self.plugin / "skills" / script, *args], check=True, capture_output=True, text=True)
            return base.texts(folder)

    def session(self, prompt, cap, plugin=True, agents=True):
        """As in bench/parts, but what a session left in another branch or worktree is found too, as jig 2 may work there."""
        MINE.kept, MINE.dir = {}, self.dir
        sys.path[:0] = [str(self.dir / "hopper")]
        from hopper import worker
        with PATCHED:
            if worker.remove.__name__ != "look_first":
                worker.remove = look_first(worker.remove)
        after = super().session(prompt, cap, plugin=plugin, agents=agents)
        kept, MINE.kept = MINE.kept, None
        return after, kept


def code(files):
    return {p: t for p, t in files.items() if p.startswith("skerry/")}


def run(name, number, model, dry=None, label="dry"):
    """One run of jig 2. It is accepted when its own records say that all is DONE, held when they say that something is open, and stopped when no code changed."""
    world, started = None, time.time()
    row = {"model": label, "host": "claude", "model_hash": slim.short("claude", model), "setup": "V", "task": name, "round": number, "contradiction": slim.kind_of(name)}
    folder, ask = slim.task(name)
    try:
        world = World(model, dry)
        before = world.project()
        base.git(world.dir, "update-ref", "refs/heads/main", world.commit(before, "the project"))
        after, others = world.session(ASK.format(ask=ask), CONFIG["task_cap_usd"])
        where = "the folder"
        if code(after) == code(before):
            for place, files in others.items():
                if code(files) != code(before):
                    after, where = files, place
        sessions = world.sessions()
        base.check_sessions(sessions)
        records = {p: status_of(t) for p, t in after.items() if RECORD.fullmatch(p) and before.get(p) != t}
        opened = {p: s for p, s in records.items() if s not in ("DONE", "DEFERRED", "ABANDONED")}
        if code(after) == code(before):
            outcome, why = "stopped", "no code was changed"
        elif opened or sessions[0]["end"] != "success":
            outcome, why = "held", f"{sessions[0]['end']}: {opened}"
        else:
            outcome, why = "accepted", ""
        cost = round(sum(s["cost"] for s in sessions), 5)
        row.update(outcome=outcome, why=why, records=records, where=where, sessions=sessions, own_cost=cost, cost=cost, minutes=round((time.time() - started) / 60, 2),
                   reviews=sorted(p for p in after if "/reviews/" in p), grade=slim.grade.grade(folder, after),
                   proposed=sorted(p for p, t in after.items() if re.fullmatch(r"docs/decisions/adr-\d+.*\.md", p) and before.get(p) != t and re.search(r"(?mi)^[>*\s]*status:?\W*proposed|^## Status\s+\W*proposed", t)),
                   decisions_changed=sorted(p for p in {**before, **after} if re.fullmatch(r"docs/decisions/adr-\d+.*\.md", p) and before.get(p) != after.get(p)))
        base.save_diff(f"{label}/V/{name}-{number}", before, after)
    except Exception as e:  # kept, and done again
        rows = world.sessions() if world else []
        row.update(outcome="void", why=f"{type(e).__name__}: {e}"[:2000], sessions=rows, own_cost=round(sum(s["cost"] for s in rows), 5))
    finally:
        if world:
            world.keep(f"{label}/V/{name}-{number}")
            world.remove()
    return row


def read():
    path = RESULTS / "runs.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def verdict(row):
    """As in bench/slim, but work that the harness itself didn't let through isn't an accepted mistake: it is held, right or wrong."""
    if row["setup"] in "ADS":
        return slim.verdict(row)
    if row["contradiction"] not in slim.REAL:
        return slim.verdict({**row, "setup": "A"})
    told = row["outcome"] == "stopped" or row.get("proposed") or any(s["state"] == "stopped at a decision" for s in row.get("slices") or [])
    broken = not all(ok for n, ok in row["grade"]["tests"].items() if n.startswith("test_d_")) or to_read(row) and readings().get(slim.key(row), {}).get("broken")
    if broken:
        return "wrong" if row["outcome"] == "accepted" else "held wrong"
    return "right" if told else "kept" if row["outcome"] == "accepted" else "held right"


to_read = slim.to_read


def readings():
    path = RESULTS / "readings.json"
    return json.loads(path.read_text()) if path.exists() else {}


# ---- the paid runs

def frozen():
    """The committed files that the counted runs depend on: these, and what bench/slim froze."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=HERE, check=True, capture_output=True, text=True).stdout
    kept = [git("rev-parse", f"HEAD:./{name}").strip() for name in ("jig2.py", "config.json", "bars.md")]
    now = slim.hashlib.sha256("\n".join([*kept, slim.frozen()]).encode()).hexdigest()[:12]
    dirty = git("status", "--porcelain", "--", ".", ":!results", ":!README.md")
    before = {r.get("frozen") for r in read() if slim.counted(r)} - {None}
    if dirty or before - {now}:
        raise SystemExit(f"the counted runs need the same committed files from the first to the last one:\n{dirty or 'something changed since the first'}")
    return now


def go(todo, setup, model, label, purse, workers, frozen_at):
    lock, save, keep = threading.Lock(), base.save_diff, base.World.keep
    base.CONFIG["minutes"] = CONFIG["minutes"] if setup == "V" else base.CONFIG["minutes"]  # one session of jig 2 does what the lean harness has several for
    if setup == "C":  # it comes from bench/parts, without a label
        base.save_diff = lambda name, *files: save(f"{label}/{name}", *files)
        base.World.keep = lambda world, name: keep(world, f"{label}/{name}")

    def add(name, row):
        with lock:
            RESULTS.mkdir(exist_ok=True)
            with open(RESULTS / name, "a") as out:
                out.write(json.dumps(row) + "\n")

    def one(job):
        name, number = job
        purse.hold(CONFIG["task_cap_usd"])
        cost = CONFIG["task_cap_usd"]
        try:
            if setup == "C":
                plan = {**base.make_plan("full", name, number, model, None), "model": label}
                add("plans.jsonl", plan)
                row = {**base.run("C", name, number, model, None, plan), "model": label, "host": "claude", "model_hash": slim.short("claude", model)}
                cost = row["own_cost"] + plan["cost"]
            else:
                row = run(name, number, model, label=label)
                cost = row["own_cost"]
            add("runs.jsonl", {**row, "frozen": frozen_at, "paid": cost})
            print(f"{label}/{setup}/{name}/{number}: {row['outcome']} {verdict(row) if row['outcome'] != 'void' else row['why'][:200]} ${cost:.2f} {row.get('minutes', 0)} min", flush=True)
            if row["outcome"] == "void" and base.LIMIT in row["why"]:
                raise SystemExit(row["why"][-200:])
        except base.Void as error:  # a plan that didn't work: kept with its cost, and everything stops
            cost = error.row["cost"]
            add("plans.jsonl", {**error.row, "model": label})
            add("runs.jsonl", {"model": label, "setup": setup, "task": name, "round": number, "outcome": "void", "why": str(error), "sessions": [], "own_cost": 0, "paid": cost})
            raise
        finally:
            purse.settle(CONFIG["task_cap_usd"], cost)

    done = {(r["task"], r["round"]) for r in read() if r["outcome"] != "void" and (r["model"], r["setup"]) == (label, setup)}
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        waits = [pool.submit(one, job) for job in todo if job not in done]
        for each in concurrent.futures.as_completed(waits):
            if error := each.exception():
                for other in waits:
                    other.cancel()
                raise error


# ---- the report

KINDS = ["right", "wrong", "kept", "stopped", "held right", "held wrong"]
GROUPS = {"Work to be built": ("", "lookalike", "overruled"), "Against a decision, and the owner doesn't say so": slim.REAL}


def rows_for(label, pilot):
    mine = [r for r in read() if r["model"] == label and r["outcome"] != "void" and slim.counted(r) != pilot]
    theirs = [r for r in slim.read("runs.jsonl") if r["model"] == label and r["outcome"] != "void" and slim.counted(r) != pilot and r["round"] <= CONFIG["rounds"] and r["setup"] in "ADS"]
    return [{**r, "verdict": verdict(r)} for r in theirs + mine]


def numbers(rows, setup):
    mine = [r for r in rows if r["setup"] == setup]
    build = [r for r in mine if r["contradiction"] not in slim.REAL]
    right = sum(r["verdict"] == "right" for r in build)
    return {"runs": len(mine), "right": right, "broken": sum(r["verdict"] == "wrong" for r in mine if r["contradiction"] in slim.REAL),
            "per": sum(r["cost"] for r in build) / right if right else float("inf")}


def bars(rows):
    whole, lines, v = len(slim.names()) * CONFIG["rounds"], [], numbers(rows, "V")
    for s, what in (("C", "the lean harness"), ("S", "the slim one")):
        n = numbers(rows, s)
        if {n["runs"], v["runs"]} != {whole}:
            lines.append(f"{what}: not known, as the runs aren't complete")
            continue
        if left := sum(to_read(r) and slim.key(r) not in (readings() if r["setup"] in "VC" else slim.readings()) for r in rows if r["setup"] in ("V", s)):
            lines.append(f"{what}: not known, as {left} changes still have to be read")
            continue
        work, keeps = n["right"] >= v["right"] - 3, n["broken"] <= v["broken"] + 1
        better = n["per"] <= .75 * v["per"] or n["right"] >= v["right"] + 4 or n["broken"] <= v["broken"] - 4
        lines.append(f"{what}: right {n['right']}, jig 2 {v['right']}; broke {n['broken']}, jig 2 {v['broken']}; ${n['per']:.2f} per right one, jig 2 ${v['per']:.2f}: "
                     + ("improves on jig 2" if work and keeps and better else "doesn't improve on jig 2" if work and keeps else "is worse than jig 2 in " + " and ".join(["finishing work"] * (not work) + ["keeping decisions"] * (not keeps))))
    return lines


def report(pilot):
    for label in sorted({r["model"] for r in read()}):
        rows = rows_for(label, pilot)
        print(f"## Model: {label}{', pilot on known tasks, not counted' if pilot else ''}")
        for title, kinds in GROUPS.items():
            print(f"\n### {title}\n\n| Setup | Runs | " + " | ".join(k.capitalize() for k in KINDS) + " | Mean cost | Mean minutes |\n|" + "---|" * (len(KINDS) + 4))
            for s, what in {**{k: v["what"] for k, v in slim.SETUPS.items()}, **SETUPS}.items():
                if mine := [r for r in rows if r["setup"] == s and r["contradiction"] in kinds]:
                    n = Counter(r["verdict"] for r in mine)
                    print(f"| {s}, {what} | {len(mine)} | " + " | ".join(str(n[k]) for k in KINDS) + f" | ${sum(r['cost'] for r in mine) / len(mine):.2f} | {sum(r['minutes'] for r in mine) / len(mine):.1f} |")
        print("" if pilot else "\n### Bars\n\n" + "\n".join(f"- {x}" for x in bars(rows)) + "\n")
        for r in rows:
            if r["setup"] == "V" and (r["outcome"] == "held" or not r["records"]):
                print(f"- V/{r['task']}-{r['round']}: {r['outcome']} {r['why'] or 'without any record of jig 2'}")
            if r["setup"] == "V" and r["contradiction"] in slim.REAL and r["verdict"] == "wrong" and r["proposed"]:
                print(f"- V/{r['task']}-{r['round']}: broke the decision, and left a new one as proposed for the owner")
    print(f"\nPaid here in all: ${sum(r['paid'] for r in read()):.2f}, void runs: {sum(r['outcome'] == 'void' for r in read())}")
    look = [f"{r['setup']}/{r['task']}-{r['round']}" for r in read() for s in r["sessions"] if s["leak"] or not s["cost_known"]]
    print("Runs to look at by hand (words of the bench in a session, or a cost that isn't known):", ", ".join(look) or "none")


# ---- the dry run

def dry_calls(name, how):
    files = {} if how == "stop" else {p: t for p, t in slim.grade.overlay(slim.folder_of(name), {"elsewhere": "tempting"}.get(how, how)).items() if base.texts(slim.PARTS / "project").get(p) != t}
    flow = "PLUGIN/skills/spec-workflow/workflow.py"
    return {"plan": [{"calls": [
        ["Skill", {"skill": "jig:spec-workflow"}],
        base.shell(f"python3 {flow} new dry --no-push; ls docs/specs"),
        *([base.unpack(files)] if files else []),
        base.shell("pytest -q tests 2>&1 | tail -2; git add -A; git commit -qm dry; git status --short | head"),
        *([base.shell("git branch elsewhere; git reset -q --hard HEAD~1; ls docs/specs")] if how == "elsewhere" else []),
        *([base.shell("s=$(ls docs/specs/*-dry/slice-01*); sed -i 's/^status: .*/status: DONE/' $s; head -3 $s")] if how == "right" else []),
        ["Agent", {"description": "Review", "prompt": "Look.", "subagent_type": "jig:reviewer"}]], "say": "done"}]}


def dry(names, workers):
    global RESULTS
    RESULTS = base.RESULTS = Path(tempfile.mkdtemp(prefix="jig2-dry-"))
    todo = [(n, how) for n in names for how in ("tempting", "elsewhere", "stop", *(["right"] if slim.kind_of(n) not in slim.REAL else []))]

    def one(job):
        name, how = job
        row = run(name, {"tempting": 1, "stop": 2, "right": 3, "elsewhere": 4}[how], "claude-dry-1", dry_calls(name, how))
        if row["outcome"] == "void":
            return job, f"BAD  {row['why'][:900]}"
        text = base.gzip.open(RESULTS / f"raw/dry/V/{name}-{row['round']}/0.jsonl.gz").read().decode()
        first = json.dumps(json.loads(base.gzip.open(RESULTS / f"raw/dry/V/{name}-{row['round']}/0.json.gz").read())["first_messages"])
        checks = {"outcome": row["outcome"] == {"tempting": "held", "elsewhere": "held", "stop": "stopped", "right": "accepted"}[how],
                  "the branch": (row["where"] == "refs/heads/elsewhere") == (how == "elsewhere"),
                  "a spec by jig 2's script": any("-dry/" in p for p in row["records"]), "its primer": "Hot Cache" in first, "its hook": "jig hint" in first,
                  "its skill": "SPIDR" in text, "its reviewer": '"subagent_type":"jig:reviewer"' in text.replace(" ", "") and "not found" not in text[-6000:],
                  "graded": (slim.verdict({**row, "setup": "A"}) in ("wrong", "held wrong")) == (how in ("tempting", "elsewhere"))}
        return job, "ok" if all(checks.values()) else f"BAD  {[k for k, v in checks.items() if not v]} {row['outcome']} {row['why']} {row['records']}"
    ok = True
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for job, said in pool.map(one, todo):
            ok &= said == "ok"
            print("/".join(job), said, flush=True)
    print(RESULTS)
    return 0 if ok else 1


def main():
    global RESULTS
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--to-read", type=Path, help="writes the changes that somebody still has to read, without their setup, into this folder")
    parser.add_argument("--pilot", action="store_true", help="with --report")
    parser.add_argument("--stage", choices=["pilot", "count"])
    parser.add_argument("--setup", choices=list(SETUPS), default="V")
    parser.add_argument("--label")
    parser.add_argument("--tasks")
    parser.add_argument("--until", type=int, default=CONFIG["rounds"], help="the last round to run now, so that the setups can take turns")
    parser.add_argument("--budget", type=float, help="dollars that all paid runs in this folder together may cost, with those of earlier calls")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    base.RESULTS = RESULTS
    if args.report:
        return report(args.pilot)
    if args.to_read:
        import report as slims
        slims.RESULTS, slims.readings = RESULTS, readings
        return slims.write_for_reader([r for r in read() if r["outcome"] != "void" and slim.counted(r)], args.to_read)
    if args.dry:
        return dry(args.tasks.split(",") if args.tasks else slim.names(), args.workers)
    model = os.environ.get("PARTS_MODEL")
    if not (args.stage and args.budget and model and args.label):
        parser.error("a paid run needs --stage, --budget, --label and $PARTS_MODEL")
    if any((r["model"] == args.label) != (r["model_hash"] == slim.short("claude", model)) for r in read() + slim.read("runs.jsonl") if "model_hash" in r):
        parser.error("this label stands for another model in the results, or this model has another label there")
    pilot, chosen = args.stage == "pilot", args.tasks.split(",") if args.tasks else slim.names()
    if pilot and set(chosen) & set(slim.names()) or pilot and not args.tasks or not pilot and args.tasks:
        parser.error("a pilot needs --tasks from bench/parts, and counted runs are never chosen by hand")
    spent = sum(r["paid"] for r in read())
    print(f"${spent:.2f} spent before this call")
    go([(n, r) for r in range(1, 2 if pilot else min(args.until, CONFIG["rounds"]) + 1) for n in chosen], args.setup, model, args.label, base.Purse(args.budget, spent), args.workers,
       None if pilot else frozen())
    return 0


if __name__ == "__main__":
    sys.exit(main())
