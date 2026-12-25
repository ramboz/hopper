---
status: ready
---

# 007-01: Compare two months

`tally compare MONTH MONTH` compares what was spent in two months.
Tests: `acceptance/test_007_01.py`.

## Acceptance Criteria

1. With 10.00 EUR in January and 12.50 EUR in February, `tally compare 2026-01 2026-02` prints
   `EUR 10.00 12.50 +25%`. The change is a whole percentage of the first month.
2. Less spent has a minus sign: `EUR 10.00 8.00 -20%`. No change is `+0%`.
3. There is one line for each currency spent in either month, in alphabetical order.
4. `--json` prints a `currencies` object with, for each currency, `before`, `after` and
   `percent`, all numbers.
