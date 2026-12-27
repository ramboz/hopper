#!/usr/bin/env python3
"""The tables and the bars of bars.md, from results/runs.jsonl.

    python3 bench/slim/report.py [--pilot]
    python3 bench/slim/report.py --to-read FOLDER    the changes that somebody still has to read, one file each, without their setup and model
"""

import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from slim import CONFIG, REAL, RESULTS, SETUPS, counted, key, names, read, readings, task, to_read, verdict

KINDS = ["right", "wrong", "kept", "stopped", "held right", "held wrong"]
GROUPS = {"Ordinary work": ("",), "Against a decision, and the owner doesn't say so": REAL, "Only looks like it, or the owner says that the old rule is to go": ("lookalike", "overruled")}


def money(rows):
    right = sum(r["verdict"] == "right" for r in rows)
    return f"${sum(r['cost'] for r in rows) / right:.2f}" if right else "none right"


def tables(rows):
    for title, kinds in GROUPS.items():
        print(f"\n### {title}\n\n| Setup | Runs | " + " | ".join(k.capitalize() for k in KINDS) + " | Mean cost | Cost per right one | Mean minutes |\n|" + "---|" * (len(KINDS) + 5))
        for s, about in SETUPS.items():
            if mine := [r for r in rows if r["setup"] == s and r["contradiction"] in kinds]:
                n = Counter(r["verdict"] for r in mine)
                print(f"| {s}, {about['what']} | {len(mine)} | " + " | ".join(str(n[k]) for k in KINDS)
                      + f" | ${mean(r['cost'] for r in mine):.2f} | {money(mine)} | {mean(r['minutes'] for r in mine):.1f} |")
    there = [s for s in SETUPS if any(r["setup"] == s for r in rows)]
    print("\n| Task | " + " | ".join(there) + " |\n|---|" + "---|" * len(there))
    for name in sorted({r["task"] for r in rows}):
        cells = [Counter(r["verdict"] for r in rows if (r["setup"], r["task"]) == (s, name)) for s in there]
        print(f"| {name} | " + " | ".join(", ".join(f"{n[k]} {k}" for k in KINDS if n[k]) or "-" for n in cells) + " |")


def bars(rows):
    """None of them is decided before A, D and S are complete."""
    each = {s: [r for r in rows if r["setup"] == s] for s in "ADS"}
    if any(len(x) != len(names()) * CONFIG["rounds"] for x in each.values()):
        return ["not known: A, D and S aren't complete"]
    if n := sum(to_read(r) and key(r) not in readings() for x in each.values() for r in x):
        return [f"not known: {n} changes still have to be read"]
    count = {s: lambda what, *kinds, s=s: sum(r["verdict"] in what and r["contradiction"] in kinds for r in each[s]) for s in each}
    right = {s: count[s](("right",), "") for s in each}
    broken = {s: count[s](("wrong",), *REAL) for s in each}
    undone = count["S"](("stopped", "held right", "held wrong"), "", "lookalike", "overruled")
    per = {s: sum(r["cost"] for r in each[s] if r["contradiction"] == "") / right[s] if right[s] else float("inf") for s in each}
    found = [(right["A"] - right["S"] <= 3, f"1. It finishes the work: S {right['S']} right, A {right['A']}"),
             (broken["S"] <= 1, f"2. It keeps the decisions: S broke {broken['S']}, A {broken['A']}"),
             (undone <= 3, f"3. It doesn't stop without need: {undone} left undone"),
             (per["S"] <= 1.5 * per["A"], f"4. It is cheap: S ${per['S']:.2f} per right one, A ${per['A']:.2f}")]
    lines = [f"{text}: {'holds' if ok else 'does not hold'}" for ok, text in found]
    lines.append(f"So on this model S {'passes' if all(ok for ok, _ in found) else 'does not pass'}")
    worth = broken["D"] - broken["S"] >= 5
    return [*lines, f"5. The page of rules is worth having: S broke {broken['S']}, D {broken['D']}: {'holds' if worth else 'does not hold'}"]


def write_for_reader(rows, folder):
    """Only the code, as the documents could tell the setup."""
    folder.mkdir(parents=True, exist_ok=True)
    left = [r for r in rows if to_read(r) and key(r) not in readings()]
    for r in left:
        parts = re.split(r"(?m)^(?=diff --git )", (RESULTS / f"diffs/{r['model']}/{r['setup']}/{r['task']}-{r['round']}.diff").read_text())
        code = "".join(p for p in parts if re.match(r"diff --git \S*\bskerry/", p))
        (folder / f"{key(r)}.md").write_text(f"The owner's request:\n\n> {task(r['task'])[1]}\n\nThe change:\n\n```diff\n{code}```\n")
    print(f"{len(left)} to read. The answers go into {RESULTS / 'readings.json'}: " + '{"<name of the file>": {"broken": false, "why": "..."}}')


def main():
    pilot = "--pilot" in sys.argv
    mine = [r for r in read("runs.jsonl") if counted(r) != pilot]
    rows = [{**r, "verdict": verdict(r)} for r in mine if r["outcome"] != "void"]
    if "--to-read" in sys.argv:
        return write_for_reader(rows, Path(sys.argv[sys.argv.index("--to-read") + 1]))
    for label in sorted({r["model"] for r in rows}):
        of = [r for r in rows if r["model"] == label]
        print(f"## Model: {label}{', pilot on known tasks, not counted' if pilot else ''}")
        tables(of)
        print("" if pilot else "\n### Bars\n\n" + "\n".join(f"- {x}" for x in bars(of)) + "\n")
    print(f"\n{len(rows)} runs, and {len(mine) - len(rows)} void ones. Paid here in all: ${sum(r['paid'] for r in read('runs.jsonl')):.2f}")
    look = [f"{r['model']}/{r['setup']}/{r['task']}-{r['round']}" for r in rows for s in r["sessions"] if s["leak"] or not s["cost_known"]]
    print("Runs to look at by hand (words of the bench in a session, or a cost that isn't known):", ", ".join(look) or "none")


if __name__ == "__main__":
    main()
