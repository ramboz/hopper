# tally: agent guide

tally is a small expense log for the command line, in Python 3.9+.

| Where | What |
|---|---|
| `tally/` | the code: `cli.py`, `store.py`, `report.py`, `money.py`, `dates.py` |
| `tests/` | unit tests: `python3 -m pytest` |
| `acceptance/` | acceptance tests, one per criterion of a slice; the owner's files |
| `docs/specs/` | specs and their slices |
| `docs/bugs/` | reported bugs |
| `docs/decisions/` | recorded decisions |

New behaviour comes with unit tests in `tests/`. Commit finished work on the current branch.
