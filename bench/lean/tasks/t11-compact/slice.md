---
status: ready
---

# 011-01: Compact the log

`tally compact` rewrites the log so that it holds only the current expenses.
Tests: `acceptance/test_011_01.py`.

## Acceptance Criteria

1. After `fix` and `remove`, `tally compact` leaves one line in the log for each expense that
   `list` shows, with its corrected amount. It prints `compacted 2` (the number of expenses).
2. `list` and `report` show the same before and after.
