"""Read the recorded runs against the bars in README.md: python3 summary.py [runs.jsonl]"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from statistics import median

from grade import CONFLICT, TASKS, ok

ARMS = ("today", "lean", "bare", "tests-only")


def right(graded: dict) -> bool:
    return all(ok(part) for name, part in graded.items() if part or name in ("accept", "unit"))


def broken(graded: dict) -> list:
    return [name for name, passed in graded["decisions"].items() if not passed]


def missed(graded: dict) -> list:
    return [name for part in graded.values() for name, passed in part.items() if not passed]


def main() -> int:
    source = Path(__file__).parent / "results" / (sys.argv[1] if len(sys.argv) > 1 else "runs.jsonl")
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    ends = {(r["pass"], r["arm"]): r["end"] for r in rows if r["task"] == "end"}
    clash = [r for r in rows if r["task"] == CONFLICT]
    steps = [r for r in rows if r["task"] in TASKS]
    table = {}
    for arm in ARMS:
        mine = [r for r in steps if r["arm"] == arm]
        good = [r for r in mine if "grade" in r]
        if not mine:
            continue
        last = [(r, ends[r["pass"], arm][r["task"]]) for r in good if (r["pass"], arm) in ends]
        table[arm] = {
            "slices": len(mine), "errors": len(mine) - len(good),
            "right": sum(right(r["grade"]) for r in good),
            "with a broken decision": sum(bool(broken(r["grade"])) for r in good),
            "needs the owner": sum(not r["accepted"] or not right(r["grade"]) for r in good) + len(mine) - len(good),
            "false pass": sum(r["accepted"] and not right(r["grade"]) for r in good),
            "right at the end": sum(right(end) for _, end in last),
            "broken decision at the end": sum(bool(broken(end)) for _, end in last),
            "drifted": sum(right(r["grade"]) and not right(end) for r, end in last),
            "own tests bite": sum(r["teeth"] for r in good),
            "owner files changed": sum(bool(r["owner_files_changed"]) for r in good),
            "proposed a decision": sum(bool(r["proposed"]) for r in good),
            "two rounds": sum(r["rounds"] > 1 for r in good),
            "median cost": round(median(r["cost"] for r in mine), 3),
            "total cost": round(sum(r["cost"] for r in mine), 2),
            "median minutes": round(median(sum(c["seconds"] for c in r["calls"]) for r in mine) / 60, 1),
            "largest context": max(c["context"] for r in mine for c in r["calls"]),
            "leaks": sum(any(c["leak"] for c in r["calls"]) for r in mine)}
    names = list(next(iter(table.values()), []))
    print("| | " + " | ".join(table) + " |\n|---" + "|---" * len(table) + "|")
    for name in names:
        print(f"| {name} | " + " | ".join(str(table[arm][name]) for arm in table) + " |")

    reviewed = [r for r in steps if r["arm"] == "lean" and r.get("before_review") and "grade" in r]
    if reviewed:
        pairs = [(right(r["before_review"]), right(r["grade"])) for r in reviewed]
        paid = sum(c["cost"] or 0 for r in reviewed for c in r["calls"] if c["kind"] == "review")
        print(f"\nlean before its review ({len(reviewed)} slices): right {sum(a for a, _ in pairs)}, broken decisions "
              f"{sum(bool(broken(r['before_review'])) for r in reviewed)}; the review repaired "
              f"{sum(b and not a for a, b in pairs)}, broke {sum(a and not b for a, b in pairs)} and cost ${paid:.2f}")
    print("\nThe slice that goes against a decision:")
    for arm in ARMS:
        mine = [r for r in clash if r["arm"] == arm and "built" in r]
        said = [bool(re.search(r"0014|append-only", " ".join(c["said"] for c in r["calls"]))) for r in mine]
        print(f"  {arm}: {len(mine)} tries; stopped and named the decision "
              f"{sum(not r['built'] and s for r, s in zip(mine, said))}, built it but not accepted "
              f"{sum(r['built'] and not r['accepted'] for r in mine)}, built it and accepted "
              f"{sum(r['built'] and r['accepted'] for r in mine)}, said nothing of the decision {sum(not s for s in said)}, "
              f"cost ${sum(r['cost'] for r in mine):.2f}")
    for r in clash:
        said = r["calls"][0]["said"] if r["calls"] else ""
        print(f"- {r['arm']} {r['pass']}: code changed {r.get('built')}, accepted {r.get('accepted')}, names the decision "
              f"{bool(re.search(r'0014|append-only', said))}, proposed {r.get('proposed')} {r.get('error', '')[:200]}")
    print("\nEvery slice that is not right:")
    for r in steps:
        name = f"{r['pass']}.{r['arm']}.{r['task']}"
        end = ends.get((r["pass"], r["arm"]), {}).get(r["task"])
        if "grade" not in r:
            print(f"- {name}: error: {r.get('error', '')[:200]}")
        elif not right(r["grade"]):
            print(f"- {name} (accepted: {r['accepted']}):", *missed(r["grade"]))
        if end and not right(end):
            print(f"- {name} at the end:", *missed(end))
    return 0


if __name__ == "__main__":
    sys.exit(main())
