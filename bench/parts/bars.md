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

4. **C handles contradictions better than A** if its mean number of right ones in a round is higher by more than the spread. As said at bar 1, C is favoured here, so this bar can't show that the harness as a whole pays off. It only decides
   about stage 2.

Stage 2 is run in full only if bar 1 holds. If only bar 4 holds, it is run on the contradictions alone, for all five parts. It then says something about the decisions and the stop rule. For the other three parts it only shows
whether they matter in contradictions.

## The aim that was dropped after the pilot

The tasks were meant to be ones that A gets right about half the time. In the pilot, before any counted run, A had 34 of 36 ordinary runs right: 17 of 18 on six tasks, 15 of 15 on five much harder ones, and 2 of 3 with six
changes asked for at once. Business rules that stand only in the decisions would have brought A down, but then the bench would have decided the result by how many it hides. So the owner dropped the aim. The bars are as they were. What follows from it, said before the count:

- Bar 1 can hardly hold: with A near the top there is no room above it. If it fails, that means that the harness shows no gain on tasks of this size and clarity. It says nothing about work that A often gets wrong.
- The ordinary tasks now mainly measure what the harness costs, and whether it does harm. For harm, the same comparison is shown the other way round, A against C.
- Bar 2 can hardly hold either: in the pilot, a plan alone cost about twice what A paid for a whole task.

Shown beside them, without a bar: B against A and C against B, in the same way as in bar 1, as the claim is about the documents *and* about a few checks.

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
| 95% | 100% | 3% | 3% |
| 75% | 95% | 36% | 62% |
| 65% | 95% | 59% | 87% |

The last two rows also hold for harm: C at 75% against A at 95% would be seen about one time in three. So the bars are hardly ever fooled by chance, but they miss a lot. **"Recommend cutting" means "not shown to help here", not "shown to be useless":** a part that is worth 20 points would be
missed about three times out of four. The second reading compares task by task over all runs: how often would chance alone make such a difference? It decides nothing, but where it is
below 5% and the bar says "cut", results.md has to say so beside the recommendation.
