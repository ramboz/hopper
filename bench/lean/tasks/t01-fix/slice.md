---
status: ready
---

# 001-01: Correct an amount

`tally fix ID AMOUNT` corrects the amount of an expense that is already logged.
Tests: `acceptance/test_001_01.py`.

## Acceptance Criteria

1. `tally fix 1 9` prints `fixed 1`. `list` then shows expense 1 with the amount 9.00, in the
   same place and with everything else about it unchanged.
2. `report` counts the corrected amount, and not the old one.
3. An expense can be corrected again; the last amount holds.
4. An id that is not in the log exits 1 and prints one line on standard error that names the id.
5. `list --json` shows each expense once, with its corrected amount. New expenses go on being
   numbered from the highest id.
