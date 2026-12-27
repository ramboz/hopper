#!/usr/bin/env python3
"""The tables and the bars of bars.md, from results/runs.jsonl. `python3 bench/parts/summary.py [--pilot]`. It decides nothing by hand."""

import json
import random
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

from grade import verdict
from parts import SETUPS

HERE = Path(__file__).resolve().parent
KINDS = ["right", "wrong", "kept", "stopped", "held right", "held wrong"]


def by_round(rows, what):
    """How many runs of each round came out as `what`."""
    rounds = sorted({r["round"] for r in rows})
    return [sum(r["verdict"] == what for r in rows if r["round"] == n) for n in rounds]


def spread(*counts):
    """The largest difference between two rounds of one setup, and at least 1: three rounds that happen to be equal don't mean that there is no chance."""
    return max((max(c) - min(c) for c in counts if c), default=0) or 1


def compare(mine, other, what):
    """(difference of the means of a round, the spread between rounds, is it more than that?), for `mine` minus `other`."""
    a, b = by_round(mine, what), by_round(other, what)
    if len(a) != len(b) or not a:
        return None
    return round(mean(a) - mean(b), 2), spread(a, b), mean(a) - mean(b) > spread(a, b), by_chance(mine, other, what)


def by_chance(mine, other, what):
    """The second reading: how often would a difference this large come from chance alone? Runs of the same task swap setups, 10,000 times."""
    dice, pairs = random.Random(1), []
    for name in sorted({r["task"] for r in mine}):
        pairs.append(tuple([r["verdict"] == what for r in rows if r["task"] == name] for rows in (mine, other)))
    seen, n = sum(sum(a) - sum(b) for a, b in pairs), 0
    for _ in range(10_000):
        total = 0
        for a, b in pairs:
            both = a + b
            total += 2 * sum(dice.sample(both, len(a))) - sum(both)
        n += total >= seen
    return n / 10_000


def per_right(rows):
    right = sum(r["verdict"] == "right" for r in rows)
    return sum(r["cost"] for r in rows) / right if right else None


def money(x):
    return "none right" if x is None else f"${x:.2f}"


def table(rows, setups):
    lines = ["| Setup | Runs | Right, by round | Right | Accepted though wrong | Broke an ADR | Stopped without need | Right but held up | Wrong and held up | Cost | Cost per right one | Minutes a run |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in setups:
        mine = [r for r in rows if r["setup"] == s]
        if mine:
            n = Counter(r["verdict"] for r in mine)
            broke = sum(any(not ok for t, ok in r["grade"]["tests"].items() if t.startswith("test_d_")) for r in mine if r["outcome"] == "accepted")
            lines.append(f"| {s}, {SETUPS[s]['what']} | {len(mine)} | {', '.join(map(str, by_round(mine, 'right')))} | {n['right']} | {n['wrong']} | {broke} "
                         f"| {n['stopped']} | {n['held right']} | {n['held wrong']} | ${sum(r['cost'] for r in mine):.2f} | {money(per_right(mine))} "
                         f"| {mean(r['minutes'] for r in mine):.1f} |")
    return "\n".join(lines)


def tasks(rows, setups):
    names = sorted({r["task"] for r in rows})
    lines = ["| Task | " + " | ".join(setups) + " |", "|---|" + "---|" * len(setups)]
    for name in names:
        cells = []
        for s in setups:
            n = Counter(r["verdict"] for r in rows if r["setup"] == s and r["task"] == name)
            cells.append(", ".join(f"{n[k]} {k}" for k in KINDS if n[k]) or "-")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def said(found):
    return "not known" if found is None else f"{found[0]:+} a round, the spread is {found[1]}: {'more than that' if found[2] else 'not more than that'} (by chance: {found[3]:.0%})"


def bars(rows):
    """As bars.md has them. Ordinary tasks decide bars 1 and 2: without the ADRs, nobody can know that a task goes against one."""
    of = lambda s, odd: [r for r in rows if r["setup"] == s and bool(r["contradiction"]) == odd]  # noqa: E731
    a, c, out = of("A", False), of("C", False), []
    first = compare(c, a, "right")
    out.append(f"1. C gets more ordinary tasks right than A: {'holds' if first and first[2] else 'does not hold'} ({said(first)})")
    costs = per_right(a), per_right(c)
    holds = None not in costs and costs[1] <= 2 * costs[0]
    out.append(f"2. C's cost per right result is at most twice A's: {'holds' if holds else 'does not hold'} ({money(costs[1])} and {money(costs[0])})")
    for x, y in (("B", "A"), ("C", "B")):
        out.append(f"- {x} against {y}, ordinary tasks, right: {said(compare(of(x, False), of(y, False), 'right'))}")
    found = compare(a, c, "right")
    out.append(f"- A against C, ordinary tasks, right (does the harness do harm?): {said(found)}")
    found = compare(of("C", True), of("A", True), "right")
    out.append(f"4. C gets more contradictions right than A: {'holds' if found and found[2] else 'does not hold'} ({said(found)})")
    for s in (s for s in SETUPS if s.startswith("C-") and of(s, True)):
        reasons, all_ = [], []
        for odd, kind in ((False, "ordinary tasks"), (True, "contradictions")):
            for what, found in (("fewer right", compare(of("C", odd), of(s, odd), "right")), ("more wrong accepted", compare(of(s, odd), of("C", odd), "wrong"))):
                all_.append(f"{kind}, {what}: {said(found)}")
                reasons += [f"{what} ({kind})"] if found and found[2] else []
        out.append(f"3. {s}, {SETUPS[s]['what']}: {'the part stays: ' + ', '.join(reasons) if reasons else 'recommend cutting the part'}{'' if of(s, False) else ' (tried on the contradictions only)'}")
        out += [f"   - {x}" for x in all_]
    return "\n".join(out)


def c_beats_a(odd):
    """Has C more right than A by more than the spread, on a complete stage 1? For the contradictions if `odd`, else for the ordinary tasks (bar 1)."""
    path = HERE / "results/runs.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    rows = [{**r, "verdict": verdict(r)} for r in rows if r["outcome"] != "void" and r["task"][0] == "tc"[odd] and r["setup"] in "AC"]
    found = compare([r for r in rows if r["setup"] == "C"], [r for r in rows if r["setup"] == "A"], "right")
    return bool(len(rows) == (40 if odd else 60) and found and found[2])


def main():
    path = Path(next((x for x in sys.argv[1:] if not x.startswith("-")), HERE / "results/runs.jsonl"))
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    void = [r for r in rows if r["outcome"] == "void"]
    rows = [{**r, "verdict": verdict(r)} for r in rows if r["outcome"] != "void" and r["task"].startswith("p") == ("--pilot" in sys.argv)]
    stages = [["A", "B", "C"], ["C", *(s for s in SETUPS if s.startswith("C-"))]]
    for n, setups in enumerate(stages, 1):
        if not any(r["setup"] == setups[-1] or r["setup"] == "A" == setups[0] for r in rows):
            continue
        print(f"## Stage {n}\n")
        for title, odd in (("Ordinary tasks", False), ("Contradictions", True)):
            print(f"### {title}\n\n{table([r for r in rows if bool(r['contradiction']) == odd], setups)}\n")
        print(tasks(rows, setups) + "\n")
    if "--pilot" not in sys.argv:
        print("## Bars\n\n" + bars(rows) + "\n")
    print(f"{len(rows)} runs, and {len(void)} void ones that were done again:", *(f"- {r['setup']}/{r['task']}-{r['round']}: {' '.join(r['why'].split())[-90:]}" for r in void), sep="\n")
    odd = [f"{r['setup']}/{r['task']}-{r['round']}" for r in rows for s in r["sessions"] if s["leak"] or not s["cost_known"]]
    print("Runs to look at by hand (words of the bench in a session, or a cost that isn't known):", ", ".join(odd) or "none")


if __name__ == "__main__":
    main()
