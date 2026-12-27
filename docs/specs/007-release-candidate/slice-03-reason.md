---
status: done
tests: acceptance/test_007_03.py
needs: 007-01
---

# 007-03: Fix the missing reason in `hopper status` when a worker didn't start

If Claude Code refuses to start, `hopper run` says why and stops. The slice is claimed by then. `hopper status` afterwards says only this, with no reason:

```
001-01: not finished
  next: the next `hopper run` goes on
```

The reason is in the log, in the line `ended`, which belongs to no slice.

## Acceptance Criteria

1. After a run in which the worker didn't start, `hopper status` gives the reason that the run gave, and `--json` has it in the slice's `reason`. The rest of the two lines stays. For a Claude Code that nobody is logged in to:
   `001-01: not finished. the worker did not start: Not logged in`.
2. The same if it failed before the slice was claimed on GitHub, as `setup` failed or `tools` names a wrong folder: ``001-01: not started. `setup` in hopper.json failed: no such package``. The slice is
   still the next one. `hopper run` itself says it once for the slice, as today.
3. The reason goes away with the next start: once a worker has started, `status` doesn't show it any more.
4. If a second try can't start, `status` says why that one didn't, and not why the first one failed. The second worker, once it starts, is told the reasons of the first try, and nothing about the failed start.
5. A start that failed is still no try and costs nothing.
6. The day's limit is no such reason. If the next try doesn't fit in the day, `status` says what it says today, as the limit may be free again tomorrow.

## Changes to tests

This is a fix, so servo wants more than the acceptance test: a new or changed test in `tests/` that fails on main's code, and not with an error, such as one for criterion 1 in a new file `tests/test_reason.py`.
See it fail before you change `hopper/`. No test of today has to change.

## Notes

- The reason is a `waits` line of the slice, written by `drive`. A full day (`DayIsFull`) writes none.
- A claimed slice keeps the reason of a failed start until a worker starts, also if a later run stops for something else before that, such as the day's limit.
  `run` still prints what it stopped for, but the slice's own line has the kept reason.
