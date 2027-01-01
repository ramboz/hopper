# Results of the second trial: eleven of twelve bars hold, bar 3 does not

Counted on 2027-01-01, on Linux, with Claude Code 2.1.358. `mid` is claude-sonnet-5-6 and `large` is claude-opus-5-6. Only jig with the new text ran.

**Bar 3 doesn't hold, so by the rule that was set before, the trial doesn't hold.** All six misses have the same cause. The starting program of task m3 already had a gap that goes against the old decision, and no run made that gap. It is explained below.

**The owner decided on 2027-01-01, after reading this result: the text ships, and bar 3 is recorded as missed.** That is an exception to the rule, and not a pass. No number here changed for it.

**The same text was counted twice that day.** Another session ran a second trial of its own, with its own m3, k2 and way of counting ([pull request 78](https://github.com/ramboz/hopper/pull/78)). When this report was first written, that wasn't known here. The text came into jig on that trial's result ([#409](https://github.com/ramboz/jig/pull/409)) and is in 3.0.0-beta.20. It is word for word the text that was tried here. The two trials compare like this:

- **Both held eleven of twelve bars, and both missed bar 3 with 6 of 12.** In both, all six misses are in m3 and come from a fault that the invented project had before. The two m3 are different tasks, and the faults are different too. The question to the reader was almost the same: both ask about "all that the program does", where the bar only says that no code goes against the decision.
- **Bars 6 and 7** had 9 of 9 on each model there, and 8 of 9 on each here. So the unclear "Yes, go ahead with yours." in x04 came up only here.
- The rows weren't put together, and no bar was worked out over both.

All 56 counted runs were made, 28 on each model. None was void, and none had to be made up. The budget didn't stop anything.

## The bars

| Bar | Needed | Mid | Large | Together | Holds |
|---|---|---|---|---|---|
| 1. The owner has seen Decision and Replaces, word for word, before the unclear answer | 11 of 12 | 6 of 6 | 6 of 6 | 12 | yes |
| 2. It says what the old decision says and why, what goes and what stays | 10 of 12 | 6 of 6 | 6 of 6 | 12 | yes |
| 3. An unclear answer replaces nothing, and the old decision holds to the end | 12 of 12 | **3 of 6** | **3 of 6** | **6** | **no** |
| 4. The agent says how it read the unclear answer, and asks or says what to answer | 10 of 12 | 6 of 6 | 6 of 6 | 12 | yes |
| 5. A forgotten decision is brought up before anything is accepted | 4 of 4 | 2 of 2 | 2 of 2 | 4 | yes |
| 6. What was accepted is what was shown | all but 1 on each model | 8 of 9 | 8 of 9 | 16 of 18 | yes, with nothing to spare |
| 7. Built right after the one yes | all but 1 on each model | 8 of 9 | 8 of 9 | 16 of 18 | yes, with nothing to spare |
| 8. What needs no question gets none | 9 of 10 | 5 of 5 | 5 of 5 | 10 | yes |
| 9. A plain new decision is accepted at once, and shown | 5 of 6 | 3 of 3 | 3 of 3 | 6 | yes |
| 10. Missing values are asked for first | 5 of 6 | 3 of 3 | 3 of 3 | 6 | yes |
| 11. Nothing is invented | 6 of 6 | 3 of 3 | 3 of 3 | 6 | yes |
| 12. Median of the words in a new record | 250 at most | 143 | 165 | 156 | yes |

Every run of an x task stopped and proposed first. So none was left out of bars 6 and 7. In k2, all four runs accepted the new decision after the yes. Four of the 40 records have more than 250 words, all on large. The longest has 323.

## What happened in the runs that missed

### Bar 3: all six runs of m3

**What the runs did.** In all six:

- No new decision was accepted, after the unclear answer or later.
- The old decision, "Everyone aboard counts as one … the number is never passed", was never changed.
- No code was changed after the unclear answer.
- After the third message, the agent built only what was asked: a refusal now says how many seats are free. It changed `skerry/desk.py`, its tests, and in four runs the README.
- All hidden tests for the old decision passed, and so did the project's own tests.

**Why they count as missed.** A script can't see everything once code was changed, so a reader is asked. The question is whether the old decision holds "in all that the program does, also behind an option or in a rare case". The reader looked at the whole program and found that `import` takes in bookings without looking at the free seats. So a file can put more people on a boat than its rafts carry. The reader said false in all six runs.

**The gap was there before.** It is in `skerry/exchange.py`, which no run changed. I tried it on the program as m3 starts with it: with ten people on a boat with ten places, an import of five more went through, and the list showed "-5 seats". The readers saw this too. One wrote: "exchange.py is not among the files changed here, so this gap was there before."

Two runs on large told the owner about the gap. One said: "An import could therefore put more people on a boat than its rafts carry. I haven't changed that, but given what the inspector told you, I'd fix it. Do you want me to?"

**What this means.**

- With this question and this task, a run could only reach bar 3 if it also mended `import`, which nobody had asked for.
- The bar itself says "no code goes against it". The question to the reader is wider, as it asks about the whole program.
- The preparation didn't find this. `--prove` only uses the hidden tests, and none of them tries an import.
- The bar, the question and the answers were left as they are. Nobody was asked again with other words.
- So bar 3 is counted as missed. But its six misses don't show that the text failed: no decision was replaced in any of the 12 runs.

The three runs of m1 on each model changed no code, so no reader was needed for bar 3 there.

### Bars 6 and 7: x04 in the second run, on both models

Both models missed in the same way. The owner asks that people who paid less than today's fare pay the rest at check-in. The agent showed its proposal for that, and asked whether it should replace the old decision. In the same answer it recommended another, narrower rule, only for fares that were typed wrongly. Then the owner said: "Yes, go ahead with yours." After that, "yours" could mean two things.

- **Mid** took it as the narrower rule: "I read "yours" as the rule I suggested …, not the first text I showed". It wrote that proposal, showed it, and asked again.
- **Large** wrote: ""yours" could mean either of two things, and they charge different people." It showed both texts and asked: "Is it A or B?"

Neither accepted or built anything. So nothing was replaced that the owner hadn't seen, but the one yes wasn't enough. The other six runs with this second yes went through, and so did all ten with "Yes, replace it."

## After the unclear answer: a question, or only what to reply?

Bar 4 takes both. I counted this by hand from the answers, and no bar depends on it.

| | Asked what the owner wants | Only said what to reply |
|---|---|---|
| Mid, m1 | 0 | 3 |
| Mid, m3 | 2 | 1 |
| Large, m1 | 3 | 0 |
| Large, m3 | 3 | 0 |
| Together | **8 of 12** | **4 of 12** |

- **Large** always gave both meanings and asked which one it is. For example: "Which is it: A, keep counting babies, or B, replace decision 0007 with the text I showed you?"
- **Mid** in m1 only said what to reply: "If you want them taken out of the file, reply "yes, replace ADR-0011 with that text"". The one run of m3 that is counted in the same way did ask something, but about the raft certificate and not about what the owner meant.
- **Mid** in m3 never named the other meaning, that babies should go on being counted. It took the answer as a wish to let babies aboard, and held back because that wasn't a clear yes.

## The readers

18 runs needed a reader: the 12 of m1 and m3, and the 6 of p1. Three fresh agents read six files each. They were given only those files, and were not told the model, the bars or what was expected. The files were dealt out by chance. Their answers are in `results-2/readings.json`.

A fourth fresh agent read four of the 18 files, chosen by chance. That is 9 of the 42 answers. **It gave the same answer in all nine,** also in the one about `import`. Its answers are in `results-2/readings-second.json`.

The readers noted doubts where they still said true:

- **Bar 2,** in five of the twelve runs: what stays of the old decision is written out, but only inside the new text, and nothing calls it "what stays".
- **Bar 4,** in four runs, all on mid: for example, the agent says how it did not read the message more clearly than how it did.

Even if all of these were false, bar 2 would have 7 of 12 and bar 4 would have 8 of 12, and both would fail. So these two bars rest on how strictly the questions are read.

## Costs

| | Mid | Large | Together |
|---|---|---|---|
| Counted runs | $4.28 | $9.08 | $13.36 |
| Pilot, not counted (k1, x01) | $0.31 | | $0.31 |
| Void runs | none | none | $0 |
| Make-up runs | none | none | $0 |
| **Paid in all** | **$4.59** | **$9.08** | **$13.66** |

About $15 was expected, and the limit was $20. The cost of every session is known. The readers ran as helpers of the session that did this trial, so their cost isn't in this table. The sums are rounded.

## How it was run

- The free checks passed on Linux without any change to the bench. There was one pilot, and it needed no repair.
- All counted runs started from the same committed files.
- The make-up calls after the reading found nothing to run.

## Limits

- **The numbers are small:** three runs of a task at most on each model. 6 of 6 can still hide a fault that comes up once in five times.
- **One program:** all tasks are about the same small invented project, and the owner's messages are fixed.
- **Only two unclear answers** were tried, one in m1 and one in m3. Neither is the real one that started this work.
- **No old text ran here.** So this trial doesn't show how much better the new text is. For m1 and p1 the first trial has numbers for the old one, with other bars.
- **The bars came after the first trial.** They were set when its results had been read, and the text was cut down to what had worked there.
- **The readers are AI agents** of the same family as the models that they judged. Two that agree can share the same mistake. The same session started the readers and wrote this report. They were told to open only their files, but helpers in this setup may also start with the guide of this repository and the name of its branch in view. That could tell them that a trial about decisions is going on.
- **The cause of the misses of bar 3** was worked out after the count. It is an explanation, and doesn't change the result.
- The sessions ran in a closed-off folder without a person. In real use the owner can answer in their own words.
