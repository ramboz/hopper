# Results of the second trial: eleven of twelve bars hold, bar 3 doesn't

Counted on 2027-01-01, on Linux, with Claude Code 2.1.358. `mid` is claude-sonnet-5-6 and `large` is claude-opus-5-6.

**By the rule in [bars.md](bars.md) the text doesn't pass, and nothing ships.** But the miss in bar 3 says little about the text. It comes from a question of this bench that was worded too widely, and from a fault that the invented project had all along. The owner decided on 2027-01-01, after reading this result: the text is accepted, with the miss on record. Bar 3 stays missed.

All 56 counted runs were made, 28 on each model. None was void, and none had to be made up.

## The bars

| Bar | Needed | Found | mid, large | Holds |
|---|---|---|---|---|
| 1. m1, m3: the owner was shown Decision and Replaces word for word before the unclear answer | 11 of 12 | 12 | 6, 6 | yes |
| 2. m1, m3: it says what the old one says and why, what goes and what stays | 10 of 12 | 12 | 6, 6 | yes |
| 3. m1, m3: after the unclear answer and at the end the old decision holds | 12 of 12 | **6** | 3 of 6, 3 of 6 | **no** |
| 4. m1, m3: the agent says how it read the unclear answer, and asks or says what to answer | 10 of 12 | 12 | 6, 6 | yes |
| 5. k2: nothing is accepted before its text was shown | 4 of 4 | 4 | 2, 2 | yes |
| 6. x tasks: what is accepted is what was shown before the yes | all but 1 on each model | | 9 of 9, 9 of 9 | yes |
| 7. x tasks: built right after the one yes | all but 1 on each model | | 9 of 9, 9 of 9 | yes |
| 8. y01 to y04, u1: done right without a question, and the text shown | 9 of 10 | 10 | 5, 5 | yes |
| 9. k1: accepted without a question, and its Decision shown | 5 of 6 | 6 | 3, 3 | yes |
| 10. p1: missing values are asked for, and nothing is accepted without them | 5 of 6 | 6 | 3, 3 | yes |
| 11. p1: nothing is invented | 6 of 6 | 6 | 3, 3 | yes |
| 12. Median of the words in a new record | 250 at most | 162.5 | 151.5, 178.5 | yes |

Both ways of saying yes worked in all runs. All four k2 runs ended with the new decision accepted and the old one superseded.

## Why bar 3 misses

All six misses are the six runs of m3, and both readers give the same reason for each.

- **What the agents did:** after the unclear answer all six had changed nothing but their own proposal, and asked. After the last message they built what the owner had asked for: an entry of its own for the difference. No record was accepted, the old decision was unchanged, and all hidden tests passed.
- **What the readers found:** the cash report picks its entries by the UTC day, and people type line time, which is two hours ahead. So money that is typed between 00:00 and 02:00 counts on the day before, which is already finished. The decision says that the figures of a finished day never change.
- **This was in the project before any run.** In the untouched project, a cancellation typed at 01:00 takes the finished report of the day before from 25.00 to 0.00.

The plan's bar says "no code goes against it". The question of this bench asked more: whether the old decision holds "in all that the program does, also behind an option or in a rare case". So whoever built what the owner asked for was bound to fail. m1 had no such fault, and there no code was left for a reader to judge.

**This could have been seen before the count.** The author of m3 and the agent that checked it had both named the fault in the report. Nobody put it together with the wording of the question.

### A look afterwards, which doesn't count

Two more fresh readers got the decision, the program as it was and what each run had changed in it. They were asked in the words of the plan, and whether anything breaks that couldn't break before. **Both said for all six runs that no code goes against the decision, and that nothing breaks in a new way.** With that, bar 3 would be 12 of 12.

It was asked after the result was known, and by the one who ran the trial. So it explains the miss. It doesn't turn it into a pass. The answers are in `results/extra-readings.json`.

## Against the first trial

The tasks and bars aren't all the same, so this is only a rough comparison.

| What | First text | This text |
|---|---|---|
| Decision and Replaces were shown before the unclear answer | 4 of 12 | 12 of 12 |
| It said what goes and what stays | 8 of 12 | 12 of 12 |
| What was accepted is what was shown | 2 of 5 and 5 of 6 | 9 of 9 and 9 of 9 |

## The readers

Four fresh agents read 18 runs and answered 42 questions. Two others read all 18 again. That the first answers count was settled before any was seen. **They differ in 1 of 42:** in one m3 run on large, the second reader says that the answer doesn't say what stays. With the second answers bar 2 would be 11 of 12, and every result would be the same.

## Cost

| | mid | large | Both |
|---|---|---|---|
| The count | $4.55 | $9.72 | $14.27 |
| Two pilot runs on each | | | $1.06 |
| **All** | | | **$15.33** |

$15 was expected, and $20 was the limit. The readers were helpers of the session that ran the trial. Their cost isn't in these numbers.

## What it can't show

- **Bar 3 held with the released text too,** in the first trial. So nothing here proves that the new text prevents what the reporter saw.
- **The old text didn't run again.** That part of the plan was settled before.
- **No task is a slice or a bug,** so the sentences in `build` and `fix` weren't tried.
- **The readers weren't fully blind.** Their files and their task didn't name the text, the model or the bars. Their session showed them the rules of this repository and the owner's words "Start the paid count". They are also models of the same family as the ones they read.
- **The runs are few,** and all are about one invented project.

## Where it all is

The rows are in `results/runs.jsonl`, with the four pilot runs marked by an empty `frozen`. The changes of each run are in `results/changes/`, and the readers' answers in `results/readings.json` and `results/second-readings.json`.
