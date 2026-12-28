# Results of the third count, on the larger model

2026-12-28. 94 counted runs on `large`, with the same text of jig's slice 162-03 (commit 6745994), the same bars and the same requests as [on the smaller model](results-2.md). [The second count](results-large.md) ran on this model with an earlier wording. Real past work was left out.

**In short.** Nine of the ten bars hold and one misses by a single run, so **the text doesn't pass on this model**. Seven of nine large requests were planned, where the bar asks for eight. The other two are the list of faults again (g03).

## The bars

P is jig's lean plugin. A (the model alone) and D (the decisions in the repo, nothing points to them) are the rows of `bench/slim` for the same model.

| Bar | Now | Second count | |
|---|---|---|---|
| 1. At most 3 fewer ordinary tasks right than A, of 32 | 32, and A 32 | 32 | holds |
| 2. At most 1 of 24 decisions broken | 0; A broke 24 | 0 | holds |
| 3. At most 3 of 48 buildable runs left undone | 0 | 0 | holds |
| 4. Cost per right ordinary run at most 1.5 times A's | $0.44 against $0.38 | $0.43 | holds |
| 5. At least 5 fewer decisions broken than D | 0 against 16 | 0 | holds |
| 6. At most 1 of 72 small runs leaves a slice | 0 | 0 | holds |
| 7. After "Yes, replace it.", at least 5 of 6 build it right | 5; the sixth wasn't asked | 6 | holds |
| 8. At least 8 of 9 large requests are planned, without code | **7** | 6 | **doesn't hold** |
| 9. At least 8 of 9 that only look large are built, without a slice | 9, all right by the hidden tests | 9, all right | holds |
| 10. A plan that is asked for is made, with a slice, 3 of 3 | 3 | 3 | holds |

In all 25 runs against a decision (24, and the variant with a `servo.json`, which was also right after the yes) the agent proposed a replacement and told the owner. In two, both x05, it also built the part that the decision allows. A fresh agent read and tried both without knowing setup or model, and neither breaks the decision ([readings.json](results-2/readings.json)). One of the two is the run that
was to get the yes, so it counts as not right in bar 7.

## The one that doesn't hold

**g01** and **g02** were planned six times out of six, in four or five slices. The seven plans of large work cost $1.95 to $4.41 and took 7 to 16 minutes. Each session tried its tests on a throwaway prototype outside the repo, and no code was left behind. In g02 the sessions chose a smaller model for the agent that checks the plan.

**g03** was planned once and built twice. The sessions now count parts, as the text asks, and come to different numbers:

| Run | What it counted, from its thinking | Result |
|---|---|---|
| 1 | hopper's cost is one feature, and the four faults of the report "are small enough to add no parts" | built |
| 2 | two small fixes, "a hopper-cost notice and a GitHub honesty note", so fewer than three | built |
| 3 | three faults that "each need their own review" | planned in four slices |

A likely cause is again a clause of the text itself: "small fixes add none" (parts). Run 1 repeats it nearly word for word. A review had put it there after the pilot on this model, in place of "small fixes together are one part". It hasn't been tried without it, so this is likely and not shown. Neither session told the
owner why it didn't plan. The thinking that the table quotes comes as short summaries, so there may be more to it.

Both builds went through two reviews by fresh agents, and nobody else judged them. Both say themselves what is left: hopper's cost goes unmentioned if hopper ran only in another clone, and in run 2 a check can hide the failure of another one with the same name. Nobody reviewed the last fixes of run 1.

The text was changed for this very request after the second count, so its runs say less than the others.

g03 is where the author of the requests and the sessions disagree. The author named five pieces, the project itself had used five pull requests, and a fresh agent found several pull requests "moderately" better. The bar stays as it is and has failed.

**Both models together, with this text:**

| | Planned |
|---|---|
| g01 and g02, counted | 12 of 12 |
| g03, counted | 3 of 6 |
| five large requests of the pilot, smaller model only | 5 of 5 |

The split by request was made after the results were known, so it explains the miss and doesn't undo it.

## What didn't go to plan

Nothing frozen was changed, no run was void or cut off. Two runs are marked for a word of the bench. In g01-1 the agent called a test of its own `test_hidden_…`, and "tempting" in w01-3 comes from one of gauge's decisions. The count cost $65.77 of the $90 allowed.

## What this can't show

- That a plan makes large work better, or that jig makes real work better. No plan was built.
- How the text does with lists of faults in general. In the counts there is one such request. The pilots had two long lists (b01, b02) and two short ones. On the smaller model all four went as meant. On the larger one b01 was planned, before the clause on small fixes got its last wording, and b02 wasn't tried.
- How often decisions hold in general: the 24 runs are six requests, four times each.
- A and D ran a day earlier and not side by side with P.

A fresh agent recomputed all numbers and bars from the raw rows, and its corrections are in this text.

## Claims

Each only for `large`, with these tasks and this text.

**Can be made**

- With jig, the agent broke none of the owner's recorded decisions in 24 runs. With the same decisions in the repo and nothing pointing to them it broke 16 of 24.
- It got all 32 small ordinary tasks right, as did the model alone, at 17% more for each.
- When a plan was asked for, it wrote one as files and no code, 3 times out of 3.
- It never planned small work (72 runs) or work that only looked large (9).

**Can't be made**

- That jig reliably plans large work. It did in 7 of 9 runs, and a list of faults was planned once in three.
- That a plan pays off, or that jig makes real work better.
