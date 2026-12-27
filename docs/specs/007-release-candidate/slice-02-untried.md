---
status: done
needs: 007-01
---

# 007-02: An untried version of Claude Code is named (taken out again)

**Taken out on 2026-12-27, the day it was merged, by the owner's word.** The line would have stood in every run from the next update of Claude Code on, and changed nothing. The owner looks every few months at
what is new in Claude Code, Copilot and Codex instead. What follows is what was built, for the record. Don't build it again.

The walls around a worker are made of Claude Code's settings, so `bench/walls` has to run again after each of its updates. Nothing reminds anybody of that, and Claude Code updates itself.

`hopper/walls.py` gets a constant `TRIED`, a text with the version that `bench/walls` was last run with: `TRIED = "2.1.339"`. The tests' stand-in for Claude Code reads it there.

## Acceptance Criteria

1. If Claude Code has another version than `TRIED`, newer or older, and slice 01 doesn't refuse it, `hopper run` says so in one line and goes on as before, with the same exit code. For 2.1.358:
   `the walls were last tried with Claude Code 2.1.339, and this is 2.1.358`. The line comes once in each run, before the first worker starts.
2. `hopper status` has the same line. With `--json` the text is in a new field `untried`, and `missing` stays empty.
3. With the version that was tried, none of this is said, and `untried` is `null`. It is also `null` if slice 01 refuses the version, or can't read it.
4. `TRIED` is the version in the heading of the last result in `bench/walls/README.md` ("## Result, …, Claude Code 2.1.339, …"), and that page says to change `TRIED` with the result after a new run.

## Changes to tests and pages

- `test_the_status_as_data` in `tests/test_all.py` holds all fields of `--json`. It gets `"untried": None`.
- README.md, under "Honest limits", says that hopper goes on with a version that wasn't tried, and says so.

## Notes

- `run` says the line right after it looks at what is missing, so also when it then stops for something else, or has nothing to start. `status --json` has `untried` then too.
- `check_claude` returns the line, and `missing()` returns the pair `(wrong, untried)`.
- Behind the walls around a worker, `tests/test_setup.py::test_the_pretend_slice_has_a_spec_like_a_real_one` fails, also without this slice: `prove.py` makes a folder in `/tmp`, and the test isn't in
  `NEEDS_MORE` of `tests/conftest.py`, which is the owner's to change.
- Acceptance tests run in a call of their own. With `tests/` in the same call, the second load of `conftest.py` doesn't notice the walls.
