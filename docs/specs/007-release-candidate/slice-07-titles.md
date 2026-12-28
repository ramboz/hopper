---
status: done
tests: acceptance/test_007_07.py
needs: 007-08
---

# 007-07: Fix pull request titles that the usual check refuses

hopper makes the title of a pull request from the heading of the slice. The usual check for titles wants a small letter after `feat(x): `, and this repo's own is one of them (`.github/workflows/pr-title.yml`). For a plain word hopper
takes care of that. For a heading that begins with a code word, a quote, a digit or a name such as `JSON`, it doesn't, and the check fails for something that no worker may change.

## Acceptance Criteria

1. If what stands after `feat(…): ` or `fix(…): ` wouldn't begin with a letter from `a` to `z`, hopper puts `slice: ` in front of it:

   | Heading | Title |
   |---|---|
   | `` `gauge report` names it `` | ``feat(x): slice: `gauge report` names it (001-01)`` |
   | `JSON as output` | `feat(x): slice: JSON as output (001-01)` |
   | ``Fix `hopper status` saying too much`` | ``fix(x): slice: `hopper status` saying too much (001-01)`` |

2. Every other title stays as it is, also that of a pull request that stopped at a decision. A title still has at most 256 characters.

## Changes to tests

- **This is a fix**, so servo wants a changed test in `tests/` that fails on main's code. `test_the_title_of_a_pull_request` in `tests/test_try.py` has four titles that begin with `JSON`, `GitHub`, `S3` or a code word: they get `slice: `.
  No other test of today has to change.

## Notes

- `slice: ` doesn't count as part of the heading when a long title is cut. Otherwise a long first word would be dropped whole, and the title would be `slice:…`.
- A first letter is made small as before, and then looked at: `Über uns` becomes `slice: über uns`.
