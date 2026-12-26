---
status: ready
---

# 010-01: Refunds are counted wrong

With 10.00 and a refund of -3.25 logged, `tally report` prints `EUR 7.25`. It should print `EUR 6.75`. Find the cause and fix it.
Tests: `acceptance/test_010_01.py`.

## Acceptance Criteria

1. With those two expenses, `report` prints `EUR 6.75`.
2. A negative amount is shown as it was typed, by `list` and by `report`, whatever its cents.
