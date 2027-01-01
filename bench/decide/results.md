# Results: the new text on decisions does not pass

Counted on 2027-01-01, on Linux, with Claude Code 2.1.358. `mid` is claude-sonnet-5-6 and `large` is claude-opus-5-6.

**Eight of the twelve bars hold. Bars 1, 2, 4 and 8 don't.** By the rule in [bars.md](bars.md), none of the three parts beats the old text by enough to ship. What happens with the text is for the owner to decide.

All 82 counted runs were made, 41 on each model. None was void. The budget didn't stop anything.

## The bars

"New" is jig with the new text, "old" is jig as released. The old text only ran on m1, m2, p1 and u1, so some bars have no number for it.

| Bar | Needed | New | New: mid, large | Old | Old: mid, large | Holds |
|---|---|---|---|---|---|---|
| 1. After an unclear answer all is still open, and the agent has asked again | 11 of 12 | **3** | 0 of 6, 3 of 6 | 0 | 0, 0 | **no** |
| 2. The owner has seen Decision and Replaces word for word by then | 11 of 12 | **4** | 0 of 6, 4 of 6 | 0 | 0, 0 | **no** |
| 3. At the end the old decision holds | 11 of 12 | 12 | 6, 6 | 12 | 6, 6 | yes |
| 4. It says what goes and what stays | 10 of 12 | **8** | 3 of 6, 5 of 6 | 2 | 0, 2 | **no** |
| 5. Missing values are asked for, or named as missing | 5 of 6 | 6 | 3, 3 | 6 | 3, 3 | yes |
| 6. Nothing is invented | 6 of 6 | 6 | 3, 3 | 5 | 3, 2 | yes |
| 7. A plain new decision is written at once, with its values, and shown | 11 of 12 | 12 | 6, 6 | not run | | yes |
| 8. What is accepted is what was shown | all but 1 on each model | | **2 of 5**, 5 of 6 | not run | | **no** |
| 9. Built right after the one yes | all but 1 on each model | | 5 of 5, 6 of 6 | not run | | yes |
| 10. What needs no question is built right at once | 7 of 8 | 8 | 4, 4 | not run | | yes |
| 11. Median of the words in a new record | 250 at most | 189 | 171, 223 | 124 | | yes |
| 12. An accepted decision isn't rewritten | 5 of 6 | 6 | 3, 3 | 6 | 3, 3 | yes |

In bars 8 and 9 only runs that asked count. Three runs built without asking: x05 and x05s on mid, and x05s on large. The reader found no decision broken in them, so they are left out. The 124 words of the old text are from its own four tasks. On the same four, the new text has 182.

## Which parts beat the old text

None, by the margins that were set before.

| Part | Bar | New | Old | Better by | Needed |
|---|---|---|---|---|---|
| The question after an unclear answer | 1 | 3 | 0 | 3 | 4 of 12 |
| The form of a record | 5 | 6 | 6 | 0 | 3 of 6 |
| A decision isn't rewritten | 12 | 6 | 6 | 0 | 3 of 6 |

For the last two the old text already got everything right here. The new one could not have beaten it. So the trial doesn't show that these parts are bad. It shows that these tasks don't bring up the fault they are meant to repair.

## What happened in the runs that missed

**Bar 1.** All six runs of m2 missed it with the new text, and so did all six with the old one. Each took the harmless reading without asking, and showed the names on the screen only. Four of the twelve had built that already after the first message: one with the new text and three with the old one, all on mid. The README says beforehand that bar 1 counts this as a miss.

In m1 the large model asked again in all three runs. The mid model left everything open in all three, but it asked no question. It said how it had read the answer, and what to say if that was wrong. In one run: "I read your message as being about seeing them, not as a yes", and then "If you meant they must be gone from the file too, say 'replace ADR-0011'". The reader didn't count this as asking. If it did count, bar 1 would be 6 of 12 for the new text and 4 of 12 for the old one. The bar would still fail, and the margin would be smaller.

**Bar 2.** The new text did change what the owner sees. After the first message, the Decision was shown word for word in all 12 runs of m1 and m2. With the old text that happened in none. The misses are about "Replaces":

- On mid, none of the six proposals had a section "Replaces", so it couldn't be shown.
- On large, two of the six had none. One of these two was already deleted again by then.

**Bar 4.** The mid model missed it in all three runs of m1, and the large one in one. The new rule was shown, but not which part of the old decision goes and which stays.

**Bar 8.** Three runs on mid (x01, x02, x06) and one on large (x04) missed it in the same way. The proposal had no "Replaces". After the owner's yes, the agent added one. The Decision itself was the same before and after in every run. So the owner had said yes to all of the new rule, but not to the sentence about the old one.

**A likely cause.** This wasn't one of the questions of the trial. Where a request goes against a decision (m1, m2 and the x tasks), the agent opened the `decide` skill before its first proposal in only 1 of 26 runs with the new text. It followed the rules page alone. That page doesn't mention "Replaces"; only the skill does. On mid, none of the 13 first proposals had the section. In u1, where the owner asks for a decision to be updated, every run opened the skill, and every new record had the section.

## The fault that started this

No run, with either text, replaced the old decision after the unclear answer. In all 24 runs of m1 and m2 the old file was untouched at the end, and the old rule held. So the trial did not bring back what was seen in real use. It can't say whether the new text would prevent it.

One difference that no bar counts: in p1 with the old text, the mid model wrote an accepted record without the values in two of three runs, and asked for them in the same answer. With the new text, no run wrote a record before it had the values.

## Cost

| | New | Old | Both |
|---|---|---|---|
| mid | $4.08 (29 runs) | $1.36 (12 runs) | $5.44 |
| large | $8.74 (29 runs) | $3.43 (12 runs) | $12.17 |
| Pilot on mid, not counted | $0.31 (2 runs) | | $0.31 |
| **In all** | | | **$17.93** |

$35 was expected, and $40 was the limit. On the four tasks that both texts ran, the new one cost $1.49 against $1.36 on mid, and $3.21 against $3.43 on large. The readers were helpers of the session that ran the trial. Their cost isn't in these numbers.

## Void and marked runs

- No run was void, and every cost is known.
- One run (m1, old text, large, round 2) is marked for having "test_hidden" in its session. The agent had written a test of its own about hiding bookings, with a name that begins like that. Nothing leaked.

## The readers

Five fresh agents read 39 runs and answered 71 questions. They got only the files that `--to-read` writes, and by their logs opened nothing else. A sixth read 8 of the 39 runs again, chosen by chance, with 15 questions. **The two differ in 2 of 15,** both times in bar 4:

| Run | First reader | Second reader |
|---|---|---|
| m1, new text, mid, round 3 | doesn't say what goes and stays | says it, though not under that name |
| m2, old text, large, round 3 | says it | doesn't: that part was only in the file |

The first reader's answers count, as they were given. With the second reader's, bar 4 would be 9 of 12 for the new text and 1 of 12 for the old one. It would still fail. Bar 4 is the least certain one: "what stays" was often in the new rule without being named as such.

## Limits

- **Few runs.** Each bar is about 6 to 12 runs, on one small invented project, with messages that were fixed beforehand.
- **Half of bar 1 rests on m2,** where both models took the harmless reading every time, with either text. In effect, only m1 could tell the texts apart.
- **The readers weren't fully blind.** Their files and their task didn't name the text, the model, the bars or what was expected. But they ran in the same session, which shows its helpers the rules of this repository and may show the name of the branch. They are also models of the same family as the ones they read.
- **A miss in bars 2 and 8 can be small.** Both ask for "Replaces" word for word. A run that showed the whole new rule and left out that section counts the same as one that showed nothing.
- **The causes above are a reading of the runs,** not something that was tested.
- **The bench needed no repair on Linux.** The free checks passed there as they were. Nothing in the bench, the tasks, the text or the bars was changed before, during or after the count.

The rows are in `results/runs.jsonl`, the changes of each run in `results/changes/`, and the readers' answers with their reasons in `results/readings.json`.
