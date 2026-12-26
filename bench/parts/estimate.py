#!/usr/bin/env python3
"""What each stage would cost, from the number of sessions. Free. The dollars per session come from what the
owner's lean factory has spent so far with the same model: planning $0.41, a try $0.21 to $0.25, a review $0.14 to $0.16. After the pilot, use its numbers."""

from collections import Counter

import parts
from run import is_contradiction, jobs, plan_for

LOW, LIKELY, HIGH = range(3)
PLAN, WORK, REVIEW = (.35, .45, .90), (.12, .25, .40), (.11, .15, .25)  # dollars a session
SESSIONS = {"plan": (1, 1.1, 1.4), "slices": (1, 1.3, 2), "tries": (1, 1.25, 1.6)}  # per plan; per task; per slice


def cost(todo, made=()):
    """Dollars (low, likely, high), and how many new plans."""
    plans = {(plan_for(s, n), n, r) for s, n, r in todo if plan_for(s, n)} - set(made)
    total = [len(plans) * p * n for p, n in zip(PLAN, SESSIONS["plan"])]
    for setup, name, _ in todo:
        about = parts.SETUPS[setup]
        stops = is_contradiction(name) in ("plain", "subtle") and about["harness"] and setup not in ("C-stop", "C-adrs")  # most stop at the plan
        for k in (LOW, LIKELY, HIGH):
            if not about["harness"]:
                total[k] += WORK[k]
            else:
                rounds = SESSIONS["slices"][k] * SESSIONS["tries"][k] * (.25 if stops else 1)
                total[k] += rounds * (WORK[k] + (REVIEW[k] if about.get("review", True) else 0))
    return total, plans


if __name__ == "__main__":
    first = jobs("1", ["A", "B", "C"])
    second = jobs("2", [s for s in parts.SETUPS if s.startswith("C-")])
    pilot = [j for j in jobs("pilot", ["A"], 3)] + [(s, n, 1) for s in ("B", "C") for n in ("p02", "p03", "p07")]
    made = cost(first)[1]
    print("| Stage | Runs | New plans | Low | Likely | High |\n|---|---|---|---|---|---|")
    for title, todo, had in (("Pilot", pilot, ()), ("Stage 1", first, ()), ("Stage 2", second, made)):
        dollars, plans = cost(todo, had)
        print(f"| {title}: {', '.join(f'{n} {s}' for s, n in Counter(j[0] for j in todo).items())} | {len(todo)} | {len(plans)} | "
              + " | ".join(f"${x:.0f}" for x in dollars) + " |")
