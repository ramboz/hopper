---
status: ready
---

# 004-01: Report in one currency

`tally report --in EUR --rates FILE` shows one total in one currency. FILE is a JSON object that gives, for each other currency, what one unit of it is worth in the chosen one: `{"USD": "0.9"}`. The rates are strings.
Tests: `acceptance/test_004_01.py`.

## Acceptance Criteria

1. With 10.00 EUR and 10.00 USD logged and the file above, it prints `EUR 19.00`.
2. `--month` limits it to that month, as it does without `--in`.
3. `--json` prints the total under `totals`, as it does without `--in`: `"totals": {"EUR":
   1900}`.
4. `--in` without `--rates`, or `--rates` without `--in`, exits 2.
5. A rates file that does not exist or is not a JSON object exits 1.
