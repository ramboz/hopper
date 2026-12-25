"""Read the recorded runs against the bars in README.md: python3 summary.py [runs.jsonl]"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import median

from grade import ok

ARMS = ("today", "lean", "bare", "tests-only")


def right(graded: dict) -> bool:
    return all(ok(part) for name, part in graded.items() if part or name in ("accept", "unit"))


def broken(graded: dict) -> list:
    return [name for name, passed in graded["decisions"].items() if not passed]


def main() -> int:
    source = Path(__file__).parent / "results" / (sys.argv[1] if len(sys.argv) > 1 else "runs.jsonl")
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    table = {}
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm]
        good = [r for r in mine if "grade" in r]
        if not mine:
            continue
        table[arm] = {
            "runs": len(mine), "errors": len(mine) - len(good),
            "right": sum(right(r["grade"]) for r in good),
            "broken decisions": sum(bool(broken(r["grade"])) for r in good),
            "needs the owner": sum(not r["accepted"] or not right(r["grade"]) for r in good) + len(mine) - len(good),
            "false pass": sum(r["accepted"] and not right(r["grade"]) for r in good),
            "own tests bite": sum(r["teeth"] for r in good),
            "owner files changed": sum(bool(r["owner_files_changed"]) for r in good),
            "proposed a decision": sum(bool(r["proposed"]) for r in good),
            "median cost": round(median(r["cost"] for r in mine), 3),
            "total cost": round(sum(r["cost"] for r in mine), 2),
            "median minutes": round(median(sum(c["seconds"] for c in r["calls"]) for r in mine) / 60, 1),
            "leaks": sum(any(c["leak"] for c in r["calls"]) for r in mine)}
    names = list(next(iter(table.values())))
    print("| | " + " | ".join(table) + " |\n|---" + "|---" * len(table) + "|")
    for name in names:
        print(f"| {name} | " + " | ".join(str(table[arm][name]) for arm in table) + " |")

    reviewed = [r for r in rows if r["arm"] == "lean" and r.get("before_review") and "grade" in r]
    if reviewed:
        pairs = [(right(r["before_review"]), right(r["grade"])) for r in reviewed]
        print(f"\nlean before its review ({len(reviewed)} runs): right {sum(a for a, _ in pairs)}, broken decisions "
              f"{sum(bool(broken(r['before_review'])) for r in reviewed)}; the review repaired "
              f"{sum(b and not a for a, b in pairs)} and broke {sum(a and not b for a, b in pairs)}")
    print("\nEvery run that is not right:")
    for r in rows:
        if "grade" not in r:
            print(f"- {r['run']}: error: {r.get('error', '')[:200]}")
        elif not right(r["grade"]):
            print(f"- {r['run']} (accepted: {r['accepted']}):",
                  *[k for part in r["grade"].values() for k, v in part.items() if not v])
    return 0


if __name__ == "__main__":
    sys.exit(main())
