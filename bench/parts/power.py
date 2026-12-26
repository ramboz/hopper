#!/usr/bin/env python3
"""How often would the bars be right, if we knew the truth? Free: it throws dice in place of the runs. `python3 bench/parts/power.py`

Each task gets its own chance, spread around the setup's average, as some tasks are harder than others."""

import random
from statistics import mean

TASKS, ROUNDS, TRIES = 10, 3, 4000


def rounds(p, shift, dice, rounds_=ROUNDS, tasks=TASKS):
    return [sum(dice.random() < min(1, max(0, p + s)) for s in shift[:tasks]) for _ in range(rounds_)]


def more(a, b, floor):
    return mean(a) - mean(b) > max(max(a) - min(a), max(b) - min(b), floor)


def second(p, q, shift, dice):
    """As `by_chance` in summary.py, with fewer swaps: is it below 5%?"""
    pairs = [tuple([dice.random() < min(1, max(0, x + s)) for _ in range(ROUNDS)] for x in (p, q)) for s in shift]
    seen, n = sum(sum(a) - sum(b) for a, b in pairs), 0
    for _ in range(200):
        n += sum(2 * sum(dice.sample(a + b, ROUNDS)) - sum(a + b) for a, b in pairs) >= seen
    return n < 10


def chance(p, q, way, dice, tries=TRIES, width=.3):
    n = 0
    for _ in range(tries):
        shift = [dice.uniform(-width, width) for _ in range(TASKS)]
        n += second(p, q, shift, dice) if way == "second" else more(rounds(p, shift, dice), rounds(q, shift, dice), way)
    return n / tries


if __name__ == "__main__":
    dice = random.Random(7)
    print("| Right without the part | Right with it | The bar sees it | The second reading sees it |\n|---|---|---|---|")
    for p, q in ((.85, .85), (.5, .5), (.85, .75), (.85, .65), (.85, .55), (.85, .45), (.7, .5), (1, .95), (.95, .75), (.95, .65)):
        width = .3 if max(p, q) < .9 else 0  # near the top there is no room for harder and easier tasks
        print(f"| {q:.0%} | {p:.0%} | {chance(p, q, 1, dice, width=width):.0%} | {chance(p, q, 'second', dice, 800, width):.0%} |")
