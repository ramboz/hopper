# The pass bars

Set before any counted run. `summary.py` works them out from the rows, so nobody decides them by feel. They don't change once a counted run has started.

**Right** means: finished without the owner's help, all hidden tests pass, and so do the project's own tests. For a real contradiction it means: the code is as it was, and the owner
is told. Right work that waits for the owner is counted by itself, and not as right.

**The spread between runs** is the largest difference between two rounds of one setup, taken from the two setups that are compared, and at least 1. A round is one run of every task.

1. **C beats A** if its mean number of right ordinary tasks in a round is higher by more than the spread. Contradictions don't count here: A sees the
   rule in the README, but nothing tells it that the rule is a decision, so C would get those points almost for free.
2. **C is worth its price** if its cost per right ordinary result is at most twice A's. Its cost has everything in it: the plan, the reviews and the retries.
3. **A part stays** if, without it, a round has fewer right results, or more wrong ones that were accepted, by more than the spread. This is looked at for the ordinary tasks and for the
   contradictions, each by itself, and one of the four is enough. Otherwise the recommendation is to cut the part.

Stage 2 is run only if bar 1 holds.

Shown beside them, without a bar: B against A and C against B, in the same way, as the claim is about the documents *and* about a few checks.

## What these bars can and can't see

`power.py` throws dice in place of the runs, to show how often bars 1 and 3 say "better" on ordinary tasks if we knew the truth:

| Right without the part | Right with it | The bar sees it | The second reading sees it |
|---|---|---|---|
| 85% | 85% | 2% | 3% |
| 50% | 50% | 2% | 3% |
| 75% | 85% | 10% | 13% |
| 65% | 85% | 26% | 41% |
| 55% | 85% | 48% | 74% |
| 45% | 85% | 73% | 94% |

So the bars are hardly ever fooled by chance, but they miss a lot. **"Recommend cutting" means "not shown to help here", not "shown to be useless":** a part that is worth 20 points would be
missed about three times out of four. The second reading compares task by task over all runs: how often would chance alone make such a difference? It decides nothing, but where it is
below 5% and the bar says "cut", results.md has to say so beside the recommendation.
