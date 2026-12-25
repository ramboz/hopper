---
status: ready
---

# 003-01: Import a CSV file

`tally import FILE` logs every row of a CSV file. The file starts with the header `date,amount,currency,category,note`.
Tests: `acceptance/test_003_01.py`.

## Acceptance Criteria

1. Each row becomes one expense, in the file's order, and the command prints `imported 2` (the
   number of rows).
2. Values may be quoted as CSV allows, for example `"Tea, cake"`.
3. Rows follow the rules of `tally add`. A row with a wrong date, amount or currency is an
   error: the command exits 1 and names the row's line in the file, counting the header as line
   1.
4. A file that does not exist exits 1.
5. A file with only the header prints `imported 0`.
