---
status: done
tests: acceptance/test_007_06.py
needs: [007-03, 007-08]
---

# 007-06: Fix the advice to merge while another check on GitHub fails or runs

hopper looks at servo's two results only. On a pull request where they were green and the check of its title had failed, `hopper status` said `merge it`. It has also said so while the project's tests were still running.
With `"merge": "auto"` it is worse: hopper then asks GitHub to merge, as long as the failed check isn't a required one.

**All checks** below means every check run and every commit status of the pull request, required or not, servo's two included. hopper asks `gh pr view <pull request> --json statusCheckRollup` for them. That reads all pages: tried on a pull request
with 171 checks. gauge judges the same answer by the same rules (gauge's slice 026-05).

## Acceptance Criteria

1. **Which checks count, and how.** Of several check runs with the same `name` and `workflowName`, only the newest counts, by `startedAt`. One that isn't `COMPLETED` and has no start time (empty, `null` or `0001-01-01T00:00:00Z`) is newer than all others.
   So a check that failed and passes later is green, and a job `test` in two workflows is two checks. A check run and a commit status with the same name are two as well.

   | GitHub says | |
   |---|---|
   | `SUCCESS`, `SKIPPED` or `NEUTRAL` | green |
   | a check run whose `status` isn't `COMPLETED`, a commit status that is `PENDING` or `EXPECTED` | still runs |
   | anything else, also a word that hopper doesn't know | has failed |

2. **What is said**, in the `reason` of a slice, for a pull request that has both of servo's results. The first that fits counts. The names are sorted, each once:

   | | `reason` |
   |---|---|
   | One or more have failed | ``a check has failed: `conventional-commit`, `lint` `` |
   | One or more still run | ``a check hasn't ended: `test (3.9)` `` |
   | No answer from GitHub, no checks in it, or something in it that is neither a `CheckRun` nor a `StatusContext` or can't be read | `GitHub doesn't say how the other checks are` |

   If there is a reason already, such as `it is behind main` or that a pull request passed without a review, both are given, with `; ` between them.
3. **`hopper status` asks GitHub each time**, so it tells how things are now, not what the log says. The end of `hopper run` does the same.
4. **If the owner merges**, the slice is `waiting for the owner` as before. In place of `merge it`, `next` begins with `look at that check`, `wait for that check` or `look at the checks on GitHub`, in the order of the table in 2. What follows
   it today stays. If the pull request is behind main or conflicts with it, `next` is as today, as it doesn't say `merge it` then. If a check still runs, or GitHub gives no answer, `hopper run` asks up to 5 times, 15 seconds apart, and then goes on.
5. **With `"merge": "auto"`**, hopper merges only if all checks are green in two looks, at least 15 seconds apart: GitHub may list a job only when the one before it has ended.
   - If one still runs, or GitHub gives no answer, hopper asks for up to 30 minutes, as for the job `servo`. An earlier run that has waited that long is enough: each later one asks once.
   - If that doesn't help, or a check has failed, the slice is `not finished`, with the reason of 2, and hopper goes on with the other slices. A later `hopper run` looks again, and merges it once all are green, with no new worker and no new review.
   - After a failed check, `next` is ``look at that check: the next `hopper run` goes on once it has passed``. Otherwise it is as today.
   - This look comes after the one for `behind main`, and before hopper goes by GitHub's own word (`blocked`, `unstable`), so that the check is named.
6. A failed check beside servo's is no failed try: no worker starts, nothing is spent, and the slice isn't `stuck`.
7. With all green, both commands say and do what they did before. `hopper status` asks nothing about a slice that is merged, closed, stuck or stopped at a decision.

## Changes to tests and pages

- **This is a fix**, so servo wants more than the acceptance test: a new or changed test in `tests/` that fails on main's code, and not with an error. See it fail before you change `hopper/`. The next bullet has one.
- `test_the_status` in `tests/test_all.py` has a slice that waits for the owner, and a `gh` that isn't there. It gets the third reason and its advice. No other test of today has to change, but `test_the_size`: see "Size" in the [spec](spec.md#size).
- `acceptance/test_007_01.py` allows for this slice already: `hopper status` without a `gh` that works keeps what the log knows of a slice, but its reason and its advice may be those of 2 and 4.
- README.md says it where it explains `merge`, and under "Honest limits" where it says that hopper merges nothing whose check isn't green. `docs/architecture.md` says it in step 8.

## Notes

Where the slice was silent:

- A reason about checks that the log has from an earlier run is left out of `status`, which gives what GitHub says now.
- The checks aren't asked for where somebody else has pushed to the branch: servo's results aren't for that commit.
- Of two runs of a check with the same start time, the worse one counts.
- With a conflict, `auto` doesn't wait for the checks: nothing could be merged.
- "An earlier run has waited" means that it ended on a check that ran or on no answer. After a failed check, a later run waits again if one runs.
- What GitHub says of merging is asked before the checks, for `behind` and `dirty`, and once more after them, as the wait can be long and GitHub lets some admins merge what is blocked. That is one more call in every merge. So `test_killed_as_it_talks_to_github` in `tests/test_all.py` kills hopper at one call more: the slice said that no other test would have to change, and was wrong there.
- Since 2027-01-01 the 30 minutes are 60, as for the job `servo`: see the notes of [004-03](../004-unattended-run/slice-03-checked.md#notes).
- A green look as the 30 minutes end gets its second look, 15 seconds later. One green look never merges.
- With `"merge": "owner"`, a pull request with a failed check still counts as one that can be merged, so hopper brings no other one up to date meanwhile.
