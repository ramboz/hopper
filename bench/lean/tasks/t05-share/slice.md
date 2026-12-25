---
status: ready
---

# 005-01: Share an expense

`tally share ID NAME NAME...` shows how one expense is divided equally among people.
Tests: `acceptance/test_005_01.py`.

## Acceptance Criteria

1. With expense 1 of 10.00 EUR, `tally share 1 ana bo` prints `ana 5.00 EUR` and `bo 5.00 EUR`,
   one line per person, in the order given.
2. `--json` prints a `shares` list of objects with `name` and `amount`, and the expense's
   `currency`.
3. An id that is not in the log exits 1.
4. At least one name is needed; without any it exits 2. The same name twice exits 2.
