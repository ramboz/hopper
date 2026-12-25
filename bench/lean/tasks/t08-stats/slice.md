---
status: ready
---

# 008-01: Statistics for a currency

`tally stats CURRENCY` shows figures about the expenses in one currency.
Tests: `acceptance/test_008_01.py`.

## Acceptance Criteria

1. With expenses of 2.00, 4.00 and 6.00 EUR, `tally stats EUR` prints three lines: `count 3`,
   `average 4.00` and `largest 6.00`.
2. `--month` limits it to that month.
3. `--json` prints an object with `currency`, `count`, `average` and `largest`.
4. A currency without expenses is not an error: the command exits 0 and prints the same three
   lines, starting with `count 0`.
