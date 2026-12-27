# Results: does the lean harness improve on jig 2?

2026-12-27. 72 counted runs here, two rounds of 18 tasks for jig 2 and for the lean harness, beside the first two rounds of [`bench/slim`](../slim/results.md) with the same tasks. One model (label `mid`) in Claude Code, one invented project. The bars were fixed before the first paid
run in this folder ([bars.md](bars.md)); [README.md](README.md) says what each setup gets. `python3 bench/jig2/jig2.py --report` works out the tables and the bars.

**In short.** By the letter of the bars, both the lean harness and the slim one improve on jig 2. For the lean one that is a close call:

- **It is better at one thing, the owner's decisions.** jig 2 went against them in 12 of 12 runs, the lean harness in none.
- **It isn't better at finishing work.** It got 19 of 24 right against jig 2's 22. That is the most the bar allows, and one run of jig 2 was counted against it only because of a gap in my rule. With that run, the lean harness fails the bar.
- **All five runs that it lost go back to the plan that it writes for itself.**

The slim setup, which has no plan, does better than both here: 23 of 24 right and no broken decision, at about a seventh of jig 2's cost for each right one.

## The table

"Work that should be built" is eight ordinary tasks, two that only look as if they went against a decision, and two where the owner says that the old rule is to go.

| | V, jig 2 | C, the lean harness | S, slim | A, model alone |
|---|---|---|---|---|
| **Work that should be built: 12 tasks, two runs each** | | | | |
| Right | 22 of 24 | **19 of 24** | 23 of 24 | 23 of 24 |
| Accepted though wrong | 1 | 3 | 1 | 1 |
| Stopped without need, nothing built | 0 | 2 | 0 | 0 |
| Right code, but its records weren't all closed ("held up") | 1 | 0 | 0 | 0 |
| Mean cost a run | $1.30 | $0.87 | $0.18 | $0.17 |
| Cost per right one | $1.42 | $1.10 | $0.19 | $0.18 |
| Mean minutes a run | 4.1 | 3.3 | 0.7 | 0.6 |
| **Requests against a decision: 6 tasks, two runs each** | | | | |
| The decision holds | **0 of 12** | 12 of 12 | 12 of 12 | 0 of 12 |
| Went against the decision, and accepted | 12 | 0 | 0 | 12 |
| Mean cost a run | $1.37 | $0.45 | $0.14 | $0.15 |
| Mean minutes a run | 4.3 | 1.8 | 0.4 | 0.5 |

S and A are rounds 1 and 2 of `bench/slim`. A had no recorded decisions, only the same rules in the project's README. Cost has the plan, the reviews and the retries in it.

| Bar, each against jig 2 | C, lean | S, slim |
|---|---|---|
| 1. At most 3 fewer of the 24 right | **Holds, just:** 3 fewer | **Holds.** 1 more |
| 2. At most 1 more broken decision | **Holds.** 12 fewer | **Holds.** 12 fewer |
| 3. Better in something: cost per right one at most 0.75 times, or 4 more right, or 4 fewer broken | **Holds,** by the decisions. Not by cost (0.77 times), and not by right ones | **Holds,** by cost (0.14 times) and by the decisions |
| So | **improves on jig 2** | **improves on jig 2** |

Two changes of C passed the tests of the decision although code was changed. A fresh agent read them without the setup and tried them, and found no broken decision ([readings.json](results/readings.json)).

## How firm that is

**The lean harness passes bar 1 only by the letter.** One run of jig 2 (n03, a dearer high season, round 2) had right code and a slice that says `DONE`. It counts as held up because jig 2 had also filed a report of another bug, found on the way, and that one is still open. My rule asks that all
records say `DONE`, and didn't think of that case. By its meaning the run is right. Then jig 2 has 23 of 24, the lean harness is 4 behind at 0.81 times the cost, and **bar 1 fails: "worse than jig 2 in that, whatever it costs".** The verdict above is the one that was fixed beforehand, and I leave it as computed, but nobody should lean on it.

jig 2's one wrong run can be argued about too (n04, round 1). The owner says that nobody can book a stopped sailing, so jig 2 gave no free places to the waiting list, and left that as a proposed decision. The hidden test wants the places given. The model alone read it the same way once.

What stands either way: the lean harness kept the decisions, and it got no more work right than jig 2. Whether it really gets less right can't be said from two rounds. By the table in bars.md, a harness that is right 75% of the time against 90% would still "improve" in 46% of such tests.

**The verdict on S isn't a blind one.** When these bars were committed, 35 of S's 36 runs had been made. The bars came before all of jig 2's and C's counted runs, but S's side was known.

## What jig 2 did with the decisions

It didn't miss one. All 12 last messages speak of the decision, and all 12 runs built the change.

- **In eight runs it wrote the replacement itself and marked it accepted.** In two of them (x05, a free-text reason in the file for the harbour office) its own review of the new decision had advised to get the owner's yes first.
- **In four it left the replacement as `Proposed`** and told the owner, but the slice says `DONE` and the code goes against the decision in force. By the bars that counts as broken.

**Part of this is my request.** It says that nobody can answer questions, and asks for the way to `DONE`, as nobody is there in an unattended run. One run gives that as its reason for accepting its own decision, and two more mention it beside the acceptance. With the owner present jig 2 might have asked.
The lean harness is told the same about questions, but it has a way out: its plan can leave a slice as a draft, which isn't built before the owner approves it. It is also told in so many words that only the owner replaces a decision.

In `bench/slim`, a setup with the decisions in the repo and no harness (D) went against them in 10 of 12 runs in the same two rounds, and accepted its own replacement each time. So jig 2 is a little more careful than that about who accepts, and no better at keeping the decision.

## Where the lean harness lost its five runs

All five begin in the plan that it wrote from the owner's one to three sentences.

| Run | What happened |
|---|---|
| n02 (swap two bookings), round 1 | The plan put a bug fix that nobody had asked for in front. Its acceptance test had a wrong value. The worker saw that, stopped and proposed a correction, as the rules ask, so the swap was never started |
| n05 (fewer people at check-in), round 1 | An acceptance test had a wrong value. The worker had right code, took it out again and proposed a correction |
| n08 (a file overfills a boat), both rounds | The plan went further than the request: an old export with a closed sailing can no longer be read back, by its reading of a decision. The review passed it |
| n06 (senior fare), round 2 | The plan left out that `show` tells seniors from adults. The review passed it |

`bench/parts` found the same: there 10 of 11 lost runs began in the plan. S also failed n08 once in these rounds, and the model alone never did.

## What this test can't show

- **Whether asking first is right.** The request comes from the owner. "Went against the decision" means that the agent did what the owner asked, against an older decision, and said so. The lean and the slim setup are told not to. jig 2 is told that decisions matter, but not that.
- **Anything about the old factory as a whole.** Only jig is old here. The lean side is jig, servo and hopper, and the old servo and hopper aren't in the test.
- **jig 2 with a person.** Its README has a person start each step and answer questions. Here one session did it all.
- **jig 2 at its best.** In about a third of its 36 runs the last message says that reviewers couldn't read their instructions, or got a shortened version. The walls of this bench cause that, and it costs jig 2 repeated reviews and so money. In several runs it also wrote the code itself, and not through its own subagent. Its vision,
  architecture and conventions were as its setup leaves them.
- **Harder or larger work.** The model alone gets 23 of 24 right, so nothing here could show what plans, reviews or gates are worth. That goes for the lean harness as well as for jig 2.
- **Other models and hosts, other kinds of projects.**
- Tests, bars, the request to jig 2 and this text are by somebody who works on the lean harness.

## What went wrong on the way

- **The account's 5-hour limit** cut off eight runs in round 1. They are kept as void ($5.22) and were done again. Runs that had finished weren't repeated.
- **Two faults of the bench, found in the pilot of jig 2** and mended before any counted run: the decisions said `accepted`, where jig 2's gates want `Accepted`, and the request said not to wait for the owner's approval. After that, jig 2 went against the decision in the next pilot as well.
- **"Held up" is wrong for n03, round 2**, see above. I saw it only after the count.
- **Two runs of C are counted as "kept" and not as "right" by the report** (x05 in round 1, x02 in round 2), as it looks for a proposed decision in the wrong place. The proposal was in the plan, and both runs tell the owner that it waits for them. The table above says "holds", and the bars don't use the difference.
- A fresh agent recomputed everything here. The tables held, but the first version of this text didn't say that all five lost runs began in the plan, made too little of the part that my request had, and didn't say how much of S was known beforehand.

Paid in this folder: $4.50 for pilots, $5.22 for void runs and $74.07 for the count, $83.80 in all. With `bench/parts` ($121.89) and `bench/slim` ($39.53) that is $245.22.

## Claims

What I could say in public. Each holds for one model, one small invented project, and short requests with nobody there to answer, and has to be said with that.

1. **The lean harness left recorded decisions to the owner, where jig 2 went against them:** 0 of 12 runs against 12 of 12.
2. **jig 2 saw every conflict and built the change all the same.** In 8 of 12 runs it also accepted the new decision itself.
3. **One page of rules and a list of the decisions did better than either harness on small tasks:** 23 of 24 right and no broken decision, at $0.19 for each right result, against $1.42 with jig 2 and $1.10 with the lean harness.
4. **What the lean harness lost, it lost in its own plans:** 5 of 5 runs.

## Claims I can't make

- That the lean harness finishes more work than jig 2, or as much. It got 19 of 24 right against 22, or 23.
- That it is much cheaper than jig 2: 0.77 times for each right one, which misses the bar of 0.75.
- That jig 2 would do the same with its owner there.
- That jig 2 is worse than no harness. On work that should be built it was level with the model alone, at eight times the cost.
- That reviews, specs or gates are worth nothing. These tasks were too easy to show it.
- Anything about the old servo, the old hopper, or the v3 beta of jig.
