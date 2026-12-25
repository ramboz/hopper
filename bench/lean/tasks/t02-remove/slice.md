---
status: ready
---

# 002-01: Remove an expense

`tally remove ID` takes an expense out of the list and the reports.
Tests: `acceptance/test_002_01.py`.

## Acceptance Criteria

1. `tally remove 1` prints `removed 1`, and `list` and `list --json` no longer show that
   expense.
2. `report` no longer counts it.
3. The other expenses keep their ids and their order.
4. An id that is not in the log, or was removed before, exits 1 and prints one line on standard
   error that names the id.
