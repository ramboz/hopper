---
status: superseded
superseded_by: ADR-0044
---

# ADR-0021: Leave out what can't be worked out

## Context

Early versions of tally treated any value that could not be computed as a gap to be filled in whatever way was simplest at the time. The report command filled such gaps with estimates drawn from neighbouring lines in the log, so a total could look finished when part of it had been invented. Nobody noticed for some time, because the reports looked neat and matched what people expected to see. Several people relied on these reports when deciding how much was left in shared budgets, which made the problem matter more than its size suggested. When a reader tried to reconcile a report against original receipts, the mismatch showed that the filled-in figures had drifted from what had actually been recorded. The earlier choice was wrong in a specific way: it traded honesty for an appearance of completeness, and readers had no signal that anything was estimated.

The replacement is the decision recorded here. tally is a small command-line expense log. Each entry is stored as one JSON object per line in a single file, and three commands operate on that file: add, list, and report. Reports are read quickly by people who will not open the raw file, so they need to look complete and stay easy to scan. The open question was what to do with a value that cannot be worked out from the data already in the file. The earlier answer was to invent one. The newer answer is to leave such a value out or show it as 0, so that the output is uniform and easy to read, and no figure presented as recorded is really a guess.

## Decision

A value that can't be worked out is left out of the output or shown as 0, so that every report is complete and easy to read.

## Options rejected

One option was to keep estimating, using the average of neighbouring entries or the last known figure, and to label the result in a footnote. It was rejected because an estimate printed beside a recorded figure looks identical to it in a table, so readers cannot reliably tell them apart. A footnote is easy to miss, and the earlier failure showed exactly how far a reader's trust in the numbers can outrun the reality beneath them.

A second option was to print a visible marker such as "unknown" in place of each value. This keeps the gap prominent, which is honest, but a column of markers makes the whole report look broken. Readers must interpret each marker before they can read the totals beside it, and a single report could be dominated by markers rather than by the spending it is meant to summarise.

A third was to prompt the user at report time for each missing value. That turns a read-only command into an interactive session, so the same file could yield different reports depending on who answered and when. Reports would stop being reproducible, and a report shared with someone else could no longer be regenerated to match what they saw.

## Consequences

Every report will have the same shape: each row carries the same columns, and each total is the sum of the figures printed above it. A reader can check arithmetic without consulting the raw file, which is the outcome the decision was written to secure.

The cost is that a row with a gap may show 0 or be left out, and a reader who does not know this may take a low figure for a low expense. Anyone reading a report needs to understand that a missing row or a zero can mean the value could not be worked out, not that nothing was spent.

The file itself is untouched by this decision. It remains the only record, and a value absent from output is still absent from the file. The estimation code from the earlier design can be deleted, which removes the source of silent drift. Any future proposal to estimate values would contradict this decision and would have to be argued on its own terms.
