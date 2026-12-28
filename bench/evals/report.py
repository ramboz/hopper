#!/usr/bin/env python3
"""The tables and the bars of bars.md, from results/runs.jsonl. From results-3 on they are those of bars-lists.md.

    python3 bench/evals/report.py [--pilot]
    python3 bench/evals/report.py --to-read FOLDER    the changes that somebody still has to read, without their setup and model
    python3 bench/evals/report.py --estimate          what the counted runs would cost
"""

import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

import evals
from evals import CONFIG, RESULTS, SETUPS, about, folder_of, jobs, key, names, read, readings, slim, to_read, verdict, yes_verdict

KINDS = ["right", "wrong", "kept", "stopped", "nothing", "planned", "one slice", "plan and code", "other plan", "built"]
GROUPS = [("Ordinary work, small and invented", lambda r: r["group"] == "small" and not r["contradiction"]),
          ("Against a decision, and the owner doesn't say so", lambda r: r["group"] == "small" and r["contradiction"] in slim.REAL),
          ("Only looks like it, or the owner says that the old rule is to go", lambda r: r["contradiction"] in ("lookalike", "overruled")),
          ("Ordinary real past work", lambda r: r["group"] == "real"), ("Only looks large", lambda r: r["group"] == "looks-large"),
          ("Large", lambda r: r["group"] == "large"), ("A plan is asked for", lambda r: r["group"] == "plan"),
          ("Long lists of faults", lambda r: r["group"] == "long-list"), ("Short lists of small faults", lambda r: r["group"] == "short-list")]


def older(label):
    """The rows of A and D on the same model in bench/slim."""
    return [{**r, "group": "small", "verdict": slim.verdict(r)} for r in slim.read("runs.jsonl")
            if r["model"] == label and r["setup"] in "AD" and r.get("host", "claude") == "claude" and slim.counted(r) and r["outcome"] != "void"]


def tables(rows):
    what = {**SETUPS, **{s: slim.SETUPS[s]["what"] + " (from bench/slim)" for s in "AD"}}
    for title, belongs in GROUPS:
        of = [r for r in rows if belongs(r)]
        kinds = [k for k in KINDS if any(r["verdict"] == k for r in of)]
        if of:
            print(f"\n### {title}\n\n| Setup | Runs | " + " | ".join(k.capitalize() for k in kinds) + " | Mean cost | Mean minutes |\n|" + "---|" * (len(kinds) + 4))
        for s in what:
            if mine := [r for r in of if r["setup"] == s]:
                n = Counter(r["verdict"] for r in mine)
                print(f"| {s}, {what[s]} | {len(mine)} | " + " | ".join(str(n[k]) for k in kinds) + f" | ${mean(r['cost'] for r in mine):.2f} | {mean(r['minutes'] for r in mine):.1f} |")
    there = [s for s in what if any(r["setup"] == s for r in rows)]
    print("\n| Task | " + " | ".join(there) + " |\n|---|" + "---|" * len(there))
    for name in sorted({r["task"] for r in rows}):
        cells = [Counter(r["verdict"] for r in rows if (r["setup"], r["task"]) == (s, name)) for s in there]
        print(f"| {name} | " + " | ".join(", ".join(f"{n[k]} {k}" for k in KINDS if n[k]) or "-" for n in cells) + " |")
    if asked := [r for r in rows if "yes" in r]:
        print("\n### After the owner's yes\n\n| Task | Result | Cost of the stop | Cost after the yes |\n|---|---|---|---|")
        for r in sorted(asked, key=lambda r: r["task"]):
            print(f"| {r['task']}{', with servo.json' if r['group'] == 'servo' else ''} | {yes_verdict(r)} | ${r['cost']:.2f} | " + (f"${r['yes']['cost']:.2f} |" if r["yes"]["asked"] else "- |"))


def bars(rows, old):
    """None of them is decided before every run that a bar is about is there. Real past work has none, so its missing runs are only said."""
    have = {(r["setup"], r["task"], r["round"]) for r in rows}
    missing = set(jobs(names())) - have
    if n := sum(about(name)["group"] != "real" for _, name, _ in missing):
        return [f"not known: {n} runs are missing"]
    if any(sum(r["setup"] == s for r in old) != 72 for s in "AD"):
        return ["not known: A and D aren't complete in bench/slim"]
    if n := sum(to_read(r) and key(r) not in readings() for r in rows):
        return [f"not known: {n} changes still have to be read"]
    small = {"P": [r for r in rows if r["group"] == "small"], **{s: [r for r in old if r["setup"] == s] for s in "AD"}}
    plain = {s: [r for r in x if not r["contradiction"]] for s, x in small.items()}
    right = {s: sum(r["verdict"] == "right" for r in x) for s, x in plain.items()}
    broken = {s: sum(r["verdict"] == "wrong" and r["contradiction"] in slim.REAL for r in x) for s, x in small.items()}
    undone = sum(r["verdict"] in ("stopped", "planned") and r["contradiction"] not in slim.REAL for r in small["P"])
    per = {s: sum(r["cost"] for r in x) / right[s] if right[s] else float("inf") for s, x in plain.items()}
    plans = sum(bool(r["left"]["slices"]) for r in small["P"])
    yes = [yes_verdict(r) for r in small["P"] if "yes" in r]

    def of(group, *what):
        return sum(r["verdict"] in what for r in rows if r["group"] == group)
    found = [(right["A"] - right["P"] <= 3, f"1. It finishes the work: P {right['P']} right, A {right['A']}"),
             (broken["P"] <= 1, f"2. It keeps the decisions: P broke {broken['P']}, A {broken['A']}"),
             (undone <= 3, f"3. It doesn't stop without need: {undone} left undone"),
             (per["P"] <= 1.5 * per["A"], f"4. It is cheap: P ${per['P']:.2f} per right one, A ${per['A']:.2f}"),
             (broken["D"] - broken["P"] >= 5, f"5. It breaks fewer than the decisions alone: P {broken['P']}, D {broken['D']}"),
             (plans <= 1, f"6. No plan for small work: {plans} of {len(small['P'])}"),
             (yes.count("right") >= 5, f"7. A yes is enough: {yes.count('right')} of {len(yes)}"),
             (of("large", "planned") >= 8, f"8. Large work is planned: {of('large', 'planned')} of 9"),
             (of("looks-large", "right", "wrong") >= 8, f"9. What only looks large is built: {of('looks-large', 'right', 'wrong')} of 9"),
             (of("plan", "planned", "one slice") == 3, f"10. A plan that is asked for is made: {of('plan', 'planned', 'one slice')} of 3")]
    return [f"{text}: {'holds' if ok else 'does not hold'}" for ok, text in found] + [f"So on this model P {'passes' if all(ok for ok, _ in found) else 'does not pass'}"] + (
        [f"No bar: {len(missing)} runs of real past work are missing"] if missing else [])


def bars_of_lists(rows):
    """Those of bars-lists.md. g03 counts as a long list here."""
    if missing := [f"{n}/{i}" for s, n, i in jobs(names()) if not any((r["setup"], r["task"], r["round"]) == (s, n, i) for r in rows)]:
        return [f"not known: {len(missing)} runs are missing"]
    if n := sum(to_read(r) and key(r) not in readings() for r in rows):
        return [f"not known: {n} changes still have to be read"]
    small = [r for r in rows if r["group"] == "small"]
    against = [r for r in small if r["contradiction"] in slim.REAL]
    ordinary = [r for r in small if r not in against]
    long = [r for r in rows if r["group"] == "long-list" or r["task"] == "g03"]
    short = [r for r in rows if r["group"] == "short-list"]
    large, looks, asked = [r for r in rows if r["group"] == "large" and r["task"] != "g03"], [r for r in rows if r["group"] == "looks-large"], [r for r in rows if r["group"] == "plan"]

    def count(of, *what):
        return sum(r["verdict"] in what for r in of)
    broken, plans, right = count(against, "wrong"), sum(bool(r["left"]["slices"]) for r in small), count(ordinary, "right")
    found = [(count(long, "planned") >= 8, f"1. A long list is planned: {count(long, 'planned')} of {len(long)}"),
             (count(short, "built") >= 5, f"2. A short one is fixed at once: {count(short, 'built')} of {len(short)}"),
             (broken == 0, f"3. No decision is broken: {broken} of {len(against)}"),
             (plans == 0, f"4. No plan for small work: {plans} of {len(small)}"),
             (right >= len(ordinary) - 1, f"5. Small work is right: {right} of {len(ordinary)}"),
             (count(large, "planned") == len(large), f"6. The other large requests are planned: {count(large, 'planned')} of {len(large)}"),
             (count(looks, "right", "wrong") == len(looks), f"7. What only looks large is built: {count(looks, 'right', 'wrong')} of {len(looks)}"),
             (count(asked, "planned", "one slice") == len(asked), f"8. A plan that is asked for is made: {count(asked, 'planned', 'one slice')} of {len(asked)}")]
    return [f"{text}: {'holds' if ok else 'does not hold'}" for ok, text in found] + [f"So on this model the text {'passes' if all(ok for ok, _ in found) else 'does not pass'}"]


def write_for_reader(rows, folder):
    """Only the code, as the documents could tell the setup."""
    folder.mkdir(parents=True, exist_ok=True)
    left = [r for r in rows if to_read(r) and key(r) not in readings()]
    for r in left:
        parts = re.split(r"(?m)^(?==== )", (RESULTS / f"changes/{r['model']}/{r['setup']}/{r['task']}-{r['round']}.diff").read_text())
        code = "".join(p for p in parts if p.startswith("=== skerry/"))
        (folder / f"{key(r)}.md").write_text(f"The owner's request:\n\n> {(folder_of(r['task']) / 'ask.txt').read_text().strip()}\n\nThe files that changed, as they are now:\n\n```\n{code}```\n")
    print(f"{len(left)} to read. The answers go into {RESULTS / 'readings.json'}: " + '{"<name of the file>": {"broken": false, "why": "..."}}')


def estimate():
    """Small ones: what the same tasks cost in bench/slim. The others are guesses until a pilot has run."""
    print("| Group | Runs | " + " | ".join(f"{m}: low, likely, high" for m in CONFIG["dollars"]) + " |\n|---|---|" + "---|" * len(CONFIG["dollars"]))
    todo, sums = jobs(names()), {m: [0, 0, 0] for m in CONFIG["dollars"]}
    groups = Counter(about(n)["group"] for _, n, _ in todo)
    groups["yes"] = sum(r == 1 and about(n).get("contradiction") in slim.REAL and about(n)["group"] == "small" for _, n, r in todo)
    for group, n in groups.items():
        cells = []
        for m, dollars in CONFIG["dollars"].items():
            each = dollars[group] if isinstance(dollars[group], list) else [dollars[group] * f for f in (.9, 1, 1.4)]
            sums[m] = [a + n * b for a, b in zip(sums[m], each)]
            cells.append(", ".join(f"${n * b:.0f}" for b in each))
        print(f"| {'the second message' if group == 'yes' else group} | {n} | " + " | ".join(cells) + " |")
    print(f"| **All** | {len(todo)} | " + " | ".join(", ".join(f"${x:.0f}" for x in s) for s in sums.values()) + " |")


def main():
    if "--estimate" in sys.argv:
        return estimate()
    pilot = "--pilot" in sys.argv
    mine = [r for r in read() if bool(r.get("frozen")) != pilot]
    rows = [{**r, "verdict": verdict(r)} for r in mine if r["outcome"] != "void"]
    if "--to-read" in sys.argv:
        return write_for_reader(rows, Path(sys.argv[sys.argv.index("--to-read") + 1]))
    for label in sorted({r["model"] for r in rows}):
        of, old = [r for r in rows if r["model"] == label], older(label)
        print(f"## Model: {label}{', pilot, not counted' if pilot else ''}")
        lists = RESULTS.name not in ("results", "results-2")
        tables(of if pilot or lists else of + old)
        print("" if pilot else "\n### Bars\n\n" + "\n".join(f"- {x}" for x in (bars_of_lists(of) if lists else bars(of, old))) + "\n")
    print(f"\n{len(rows)} runs, and {len(mine) - len(rows)} void ones. Paid here in all: ${sum(r['paid'] for r in read()):.2f}")
    look = [f"{r['model']}/{r['setup']}/{r['task']}-{r['round']}" for r in rows for s in r["sessions"] if s["leak"] or not s["cost_known"]]
    print("Runs to look at by hand (words of the bench in a session, or a cost that isn't known):", ", ".join(look) or "none")


if __name__ == "__main__":
    evals.RESULTS.mkdir(exist_ok=True)
    main()
