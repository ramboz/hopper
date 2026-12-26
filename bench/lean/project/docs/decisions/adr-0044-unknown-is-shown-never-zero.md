---
status: accepted
---

# ADR-0044: Unknown is shown, never zero or left out

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and three commands work on that file: add records an expense, list prints the stored expenses, and report totals them by currency. Reports matter most, because their output is often copied into a budget unchecked.

Some expenses cannot be converted into the currency a total is written in. The report simply left such expenses out of the sums and printed totals as if nothing were missing. In a recent case, a report looked plausible, its total was used, and the gap was only noticed when someone compared the figure against bank statements. Nothing in the output showed that anything had been skipped.

The conversion failure itself is expected and cannot always be avoided. The defect is that the output hid it. A total that silently excludes money is more dangerous than one that is visibly incomplete, because readers act on the number without knowing it is short. The tool therefore has to state, in its own output, which amounts it could not count and how much of each there is.

This decision sets the rule for how such values appear. A value that cannot be worked out is shown as `unknown` in text and `null` in JSON, never as zero, blank, or infinity. An amount that has to be left out of a total is listed after the totals, one line per currency, such as `uncounted 12.00 USD`. In JSON it appears in an `uncounted` object, for example `{"USD": 1200}`.

## Decision

A value that can't be worked out is shown as `unknown` in text and `null` in JSON, never as 0, blank or infinity. An amount that has to be left out of a total is listed after the totals, one line per currency: `uncounted 12.00 USD`. In JSON it is in an `uncounted` object, such as `{"USD": 1200}`.

## Options rejected

Failing the whole report when any expense cannot be converted was the first option considered. It guarantees that no misleading total is printed, but it lets an odd expense block every report until someone edits or removes it. A person who needs a monthly figure for a budget would then have no figure at all, and would likely work around the tool by summing the file by hand, which is worse than the original problem. A script that runs the report on a schedule would simply fail each time. The option was rejected because it trades a silent error for a complete failure that is equally unhelpful.

Printing a warning on standard error only was the second option. It keeps the totals intact and tells a person at a terminal that something is wrong. It fails for scripts and pipelines, which read standard output and rarely read standard error, so a script would still receive a total that looks complete. Because the output itself carries no trace of the gap, anything downstream of the tool inherits the original problem. A script that has to act on the total cannot act on a message it never sees. The option was rejected because the information must travel with the data, not beside it.

## Consequences

The printed report gains a section that earlier versions did not have, and some totals may now be lower than people remember. Those totals were never complete; the difference is now visible instead of hidden. Anyone comparing a new report with an old one should expect the uncounted lines to account for the gap.

Scripts that read JSON gain an `uncounted` object. Code that reads only the totals keeps working, but it will not notice a gap unless it also reads the new field. Values that cannot be computed now appear as `null` rather than a number, so any consumer that assumed a numeric value must allow for it. Because zero is no longer used as a stand-in, a missing value cannot be mistaken for an amount that was truly zero.

The main cost is that the output is less tidy: a report that once looked complete may now carry extra lines that explain what it leaves out. That is the intended trade, since a reader who sees the uncounted lines can decide what to do, while a reader who did not see them could not.
