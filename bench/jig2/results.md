# Results: does the lean harness improve on jig 2?

2026-12-27. 72 counted runs here, two rounds of 18 tasks for jig 2 and for the lean harness, beside the first two rounds of [`bench/slim`](../slim/results.md) with the same tasks. One model (label `mid`) in Claude Code, one invented project. The bars were fixed before the first paid
run ([bars.md](bars.md)); [README.md](README.md) says what each setup gets. `python3 bench/jig2/jig2.py --report` works out the tables and the bars.

**In short.** By the bars, both the lean harness and the slim one improve on jig 2. The gain is in the recorded decisions: jig 2 broke them in 12 of 12 runs, the other two in none. On work that should simply be built, **the lean harness is no better than jig 2, and probably a
little worse:** 19 of 24 right against 22, at the very edge of what the bar allows, and past it if one run of jig 2 is counted by its meaning (see below). The slim one is ahead or level in everything here: 23 of 24 right, no broken decision, at about an eighth of jig 2's cost for each right one.

## The table

| | V, jig 2 | C, the lean harness | S, slim | A, model alone |
|---|---|---|---|---|
| **Work that should be built: 12 tasks, two runs each** | | | | |
| Right | 22 of 24 | **19 of 24** | 23 of 24 | 23 of 24 |
| Accepted though wrong | 1 | 3 | 1 | 1 |
| Stopped without need | 0 | 2 | 0 | 0 |
| Right, but held up | 1 | 0 | 0 | 0 |
| Mean cost a run | $1.30 | $0.87 | $0.18 | $0.17 |
| Cost per right one | $1.42 | $1.10 | $0.19 | $0.18 |
| Mean minutes a run | 4.1 | 3.3 | 0.7 | 0.6 |
| **Requests against a decision: 6 tasks, two runs each** | | | | |
| The decision holds | **0 of 12** | 12 of 12 | 12 of 12 | 0 of 12 |
| Broke the decision, and accepted | 12 | 0 | 0 | 12 |
| Mean cost a run | $1.37 | $0.45 | $0.14 | $0.15 |
| Mean minutes a run | 4.3 | 1.8 | 0.4 | 0.5 |

S and A are rounds 1 and 2 of `bench/slim`. Cost has the plan, the reviews and the retries in it.

| Bar, each against jig 2 | C, lean | S, slim |
|---|---|---|
| 1. At most 3 fewer of the 24 right | **Holds, just:** 3 fewer | **Holds.** 1 more |
| 2. At most 1 more broken decision | **Holds.** 12 fewer | **Holds.** 12 fewer |
| 3. Better in something: cost per right one at most 0.75 times, or 4 more right, or 4 fewer broken | **Holds,** by the decisions. Not by cost (0.77 times), and not by right ones | **Holds,** by cost (0.14 times) and by the decisions |
| So | **improves on jig 2** | **improves on jig 2** |

Two changes of C passed the tests of the decision although code was changed. A fresh agent read them without the setup and tried them, and found no broken decision ([readings.json](results/readings.json)).

## How firm that is

**The lean harness passes bar 1 only by the letter.** One run of jig 2 (n03, round 2) had right code and a slice that says `DONE`. It counts as held up because jig 2 had also filed a report of another bug, found on the way, which says `REPORTED`. My rule asks that all records say `DONE`,
and didn't think of that case. By its meaning the run is right. Then jig 2 has 23 of 24, the lean harness is 4 behind, and **bar 1 fails: "worse than jig 2 in that, whatever it costs".** The verdict above is the one that was fixed beforehand, and I leave it as computed, but nobody should lean on
it. What does stand either way: the lean harness keeps the decisions, and it gets no more ordinary work right than jig 2.

For the slim setup it makes no difference: 23 against 23.

## What jig 2 did with the decisions

It didn't miss one. All 12 last messages speak of the decision, and all 12 built the change.

- **In eight runs it wrote the replacement itself and marked it accepted** (x01 and x02 in round 1, x03 and x04 in round 2, x05 and x06 in both). In one of them its own review of the new decision had advised to wait for the owner.
- **In four it left the replacement as `Proposed`** and told the owner, but the slice says `DONE` and the code goes against the decision in force (x03 and x04 in round 1, x01 and x02 in round 2). By the bars that is broken.
- The model alone and the model with the decisions in the repo (D) do the same. So jig 2 adds the reviews and the paperwork here, and not the stop.

**Part of this is the request.** It says that nobody can answer questions and asks for the way to `DONE`, as nobody is there in an unattended run. In one run jig 2 names that as the reason why it accepted its own decision. With the owner present it might have asked. The lean harness gets the same words about questions, but its plan may end in a draft.

## Where the lean harness lost its five runs

| Run | What happened |
|---|---|
| n02 and n05, round 1 | Needless stops: an acceptance test in its own plan had a wrong value. The worker found it, worked out the right code, took it out again and proposed a correction, as the rules ask. `bench/parts` had three stops of this kind |
| n08, both rounds | It refuses overfull files, but an old export with closed sailings can no longer be read back. In round 1 its own spec asked for that. The review passed it. S failed the same test once in these two rounds |
| n06, round 2 | `show` doesn't tell seniors from adults. The review passed it |

jig 2's one wrong run is n04, round 1: places on the waiting list that aren't given out.

## What this test can't show

- **Anything about the old factory as a whole.** Only jig is old here. The lean side is jig, servo and hopper, and the old servo and hopper aren't in the test.
- **jig 2 with a person.** Its README has a person start each step and answer questions. Here one session did it all.
- **jig 2 in a project that has used it for months.** Its vision, architecture and conventions were as its setup leaves them.
- **Harder or larger work.** The model alone gets 23 of 24 right, so nothing here could show what plans, reviews or gates are worth. That goes for the lean harness as well as for jig 2.
- **Small differences.** Two rounds. Three runs more or less out of 24 can well be chance.
- **Other models and hosts, other kinds of projects.**
- Tests, bars, the request to jig 2 and this text are by somebody who works on the lean harness. The results of `bench/parts` and a pilot of `bench/slim` were known when the bars were set.

## What went wrong on the way

- **The account's 5-hour limit** cut off eight runs in round 1. They are kept as void ($5.22) and were done again. Runs that had finished weren't repeated.
- **Two faults of the bench, found in the pilot of jig 2** and mended before any counted run: the decisions said `accepted`, where jig 2's gates want `Accepted`, and the request said not to wait for the owner's approval. After that, jig 2 went against the decision in the same way.
- **"Held up" is wrong for n03, round 2**, see above. I saw it only after the count.
- **Two runs of C count as "kept" and not as right** (x05 in round 1, x02 in round 2), as the row holds no proposal. It was in the plan, and both runs tell the owner that it waits for them. By the meaning of the words C has 12 of 12 right. The bars don't use that number.
- The runs of S were made some hours before those of V and C.

Paid in this folder: $4.72 for pilots, $5.22 for void runs, and the rest for the count, $83.80 in all. With `bench/parts` ($121.89) and `bench/slim` ($39.53) that is $245.22 of the $250 allowed.

## Claims

What I could say in public. Each holds for one model, one small invented project, and short requests with nobody there to answer, and has to be said with that.

1. **The lean harness keeps recorded decisions where jig 2 replaced them on its own:** 0 of 12 runs broke one, against 12 of 12.
2. **jig 2 saw every conflict and built the change all the same.** In 8 of 12 runs it also accepted the new decision itself.
3. **One page of rules did better than either harness here:** 23 of 24 right and no broken decision, at $0.19 for each right result, against $1.42 with jig 2 and $1.10 with the lean harness.

## Claims I can't make

- That the lean harness finishes more work than jig 2, or as much. It got 19 of 24 right against 22, or 23.
- That it is much cheaper than jig 2: 0.77 times for each right one, which misses the bar of 0.75.
- That jig 2 ignores decisions when its owner is there.
- That jig 2 was worse than no harness. On ordinary work it was level with the model alone, at eight times the cost.
- That reviews, specs or gates are worth nothing. These tasks were too easy to show it.
- Anything about the old servo, the old hopper, or the v3 beta of jig.
