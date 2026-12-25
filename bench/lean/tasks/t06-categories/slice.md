---
status: ready
---

# 006-01: Report by category

`tally report --by-category` splits the totals by category.
Tests: `acceptance/test_006_01.py`.

## Acceptance Criteria

1. It prints one line per currency and category, such as `EUR Food 12.50`, sorted by currency
   and then by category.
2. `--month` limits it to that month.
3. `--json` adds a `categories` list of objects with `currency`, `category` and `amount`, in the
   same order. `totals` stays as it is.
4. Without `--by-category`, the output of `report` does not change.
