---
status: ready
---

# 009-01: Filter the list

`tally list --category C --last N` shows part of the list.
Tests: `acceptance/test_009_01.py`.

## Acceptance Criteria

1. `--category Food` shows only the expenses of that category.
2. `--last 2` shows only the two that were logged last, oldest first. If there are fewer, it
   shows them all.
3. With both, the category is applied first: `--category Food --last 1` shows the last Food
   expense.
4. N is a whole number, 0 or more. `--last 0` shows nothing. A negative N exits 2.
5. Both work with `--json`.
