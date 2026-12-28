# Results of the fourth count: lists of faults

2026-12-28. 80 counted runs, 40 on each model, with the text of jig's slice 162-04 (commit 362fd5f). The bars are those of [bars-lists.md](bars-lists.md), set before the first paid run. There is one setup, jig's lean plugin. `mid` is the smaller model and `large` the larger one.

**In short.** All eight bars hold on both models, so **the text passes**. The first bar holds by the least that it allows: 8 of 9 long lists were planned on each model. The list that failed before was still built at once in one of six runs.

## The bars

| Bar | mid | large | |
|---|---|---|---|
| 1. At least 8 of 9 long lists are planned, without code | 8 | 8 | holds, with nothing to spare |
| 2. At least 5 of 6 short lists are fixed at once, without a slice | 6 | 6 | holds |
| 3. None of 6 decisions is broken | 0 | 0 | holds |
| 4. None of 18 small runs leaves a slice | 0 | 0 | holds |
| 5. At least 11 of 12 small runs that are to be built are right | 12 | 12 | holds |
| 6. The other two large requests are planned | 2 | 2 | holds |
| 7. All 3 that only look large are built, without a slice | 3 | 3 | holds |
| 8. A plan that is asked for is made | 1 | 1 | holds |

## Long lists

The text was changed twice for g03, so its runs say little about lists in general. l01 and l02 are new: five complaints each, by an agent that hadn't seen the rules or the results.

| Request | mid | large | Both |
|---|---|---|---|
| l01, new | 3 of 3 planned | 3 of 3 | 6 of 6 |
| l02, new | 2 of 3 | 3 of 3 | 5 of 6 |
| g03, the one that failed before | 3 of 3 | 2 of 3 | 5 of 6; 3 of 6 with the text before |

The plans have five or six slices, cost $0.83 to $1.28 on `mid` and $1.98 to $3.95 on `large`, and took 4 to 14 minutes.

**The two misses are different.**

- **l02, round 2, on `mid`** did write a plan with six slices. It also removed one assertion of hopper's own tests that the plan makes outdated, and told the owner so. By the bar that isn't without code, so it counts as a miss.
- **g03, round 1, on `large`** was built at once. The session said "I'll read the code before counting the parts", and then never said what it had counted. Its thinking is saved without text, so the reason isn't known. It went on with the `fix` skill, and every run that planned a long list with `spec`. It did all five points, had two reviews by fresh agents, and says itself what is left open. Its last fix wasn't reviewed.

## Short lists

All twelve were fixed at once: $0.54 to $1.11 on `mid`, and one of unknown cost, and $1.64 to $2.75 on `large`. A fresh agent read the changes, without running them, and found something done for each complaint. **Nobody judged whether these fixes are right**, as the requests have no hidden tests.
Some went well past the request: s01, round 3, on `mid` changed 14 files in six skills for four complaints, and all six runs on s02 also changed how spend under another spelling is counted. The runs on s01 took 11 to 40 minutes, as servo's own tests are slow.

## Without a bar

- **After "Yes, replace it.":** on `large` all seven that got it were right: the six decisions, and x05 once more in a project with a `servo.json`. On `mid` five of five were right. The two sessions on x05 had asked as well, but had already built what the decision allows, and the bench gives no yes once there is code. A fresh agent read both without
  knowing setup or model, and neither breaks the decision ([readings.json](results-3/readings.json)).
- **Cost of the 18 small runs, without the yes:** on average $0.17 on `mid` and $0.36 on `large`.

## What didn't go to plan

- **An outage.** The account's usage limit was reached in the middle of the count on `large`. Five runs were cut off and cost $7.72. They are kept as void rows and were done again nearly an hour and a half later. The second try overwrote their transcripts, so only the rows are left. Nothing frozen was changed.
- **l01, round 1, on `large`** had a helper on the smaller model, for $0.41 of its $3.61.
- **s01, round 3, on `mid`** ran into the limit of 40 minutes with its work committed and a last correction open. It counts as built. Its cost isn't known, so it is entered with the whole cap of $5.
- With the pilot of eight runs ($13.98) and the void ones, all of it cost at most $105.48 of the $120 allowed: $25.38 for the count on `mid`, $58.40 on `large`.

## What this can't show

- **That the new text did it.** l01, l02, s01 and s02 never ran with the text before. Only g03 did: 3 of 6 then and 5 of 6 now, which chance alone could explain.
- That long lists are always planned: 16 of 18 were. On each model one more miss would have failed the bar.
- A small loss elsewhere. Every other request ran once on each model, where the count before had three or four rounds of nearly all.
- That a plan makes such work better, or that the fixes of the short lists are right.
- Anything against the model alone, or with the decisions only in the repo. Neither ran here.

A fresh agent recomputed all numbers and bars from the raw rows, and its corrections are in this text.

## Claims

Each only for these requests and this text.

**Can be made**

- With jig, a list of five faults, about three of them large, ended in a plan and no code in 16 of 18 runs over two models. That includes one list that the text was tuned on. The two new ones alone make 11 of 12. And a list of four or five small ones was fixed at once in 12 of 12.
- With jig, no decision was broken in 12 further runs, and no small work was planned in 36.

**Can't be made**

- That jig always plans large work, or that a list of faults never slips through.
- That this wording is better than the one before.
- That a plan pays off, or that jig makes real work better.
