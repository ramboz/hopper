---
status: accepted
---

# ADR-0018: No thousands separators

## Context

tally is a small command-line expense log for a single user who tracks a household budget from a terminal. Each expense is stored as one JSON object per line in a plain text file, which keeps the data easy to inspect, back up, and diff. The program has three commands: add appends a new expense, list prints expenses in the order they were entered, and report totals spending by category for a chosen period.

This decision concerns how monetary amounts appear in the output of list and report. The first version printed amounts with a comma between thousands groups and a period before the cents, following the convention of the author's locale. In practice the output is copied into a spreadsheet and a banking app, and the grouped form caused two problems. Some spreadsheet imports read the comma as a decimal separator, so a value such as 1,250.40 landed in the wrong cell or failed to parse. Large monthly totals were also hard to compare by eye when grouping changed from one line to the next.

Input already accepts plain decimal amounts without grouping, so the output side needs one predictable format. tally is not a localized application and has no requirement to match a regional display convention. The same printed amounts are also piped into a monthly script the author wrote, which splits each line on whitespace and reads the second field. What matters is that downstream tools can parse the output without guessing about locale, and that a person can read it quickly in a narrow terminal.

## Decision

Amounts are shown without separators between thousands, with a point before the cents.

## Options rejected

**Keep the thousands separators and make them switchable through an environment variable.** This preserves the familiar form for anyone who wants it. However, the output then depends on a setting that a reader of a copied figure may not know. A figure pasted into a spreadsheet could parse correctly on one machine and fail on another, which is the failure this decision is meant to remove.

**Follow the operating system's locale for formatting.** Output would then differ between computers, so the same report generated on two machines would not match. Locale-aware formatting also depends on system locale data that a small tool should not need to load. Test output would depend on the environment in which the tests happen to run, which makes failures hard to reproduce.

**Use a space as the grouping character.** This avoids the comma problem, but spreadsheet importers still split on whitespace in some configurations. A space inside a number also breaks tab-separated copying and makes column alignment in plain text tables harder to reason about. The gain in readability is small compared with these costs, and the monthly script would need its parsing changed as well.

## Consequences

List and report output will show amounts as plain digits with a point before the cents, so a value appears as 1250.40 rather than 1,250.40. Spreadsheet imports and copy-paste into other tools will parse these values without any locale setting, which removes the failure that prompted the change. The cost is that large totals are harder to read at a glance, since the reader must count digits. Anyone used to grouped figures will need a short adjustment period.

The formatter stays short, and tally gains no dependency on system locale data. Stored files are unchanged, because storage is unaffected and only printed output differs. Tests that compare report text must expect the new form. Any example output in the README that shows grouped amounts should be updated when that section is next edited, so the documentation matches what the program prints.
