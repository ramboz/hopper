---
status: done
---

# 004-01: The next slice, and what it may cost

## Acceptance Criteria

1. `hopper.json`, `servo.json` and the slices are read from main as it is on the remote now. What the working copy or a branch says changes
   nothing.
2. Without `hopper.json` or `servo.json` on main, hopper starts nothing, says which is missing and exits 2. The same for a `hopper.json`
   that is not valid: an unknown key, a missing `model`, `max_usd` or `max_usd_per_day`, a short model name such as `sonnet`, a number that is
   zero or less, or a `merge` other than `owner` and `auto`. The message names the key.
3. The next slice is the first by id that is `ready` on main, has `tests:`, has every slice of its `needs:` `done` on main, and has no branch
   `hopper/<id>` on the remote.
4. Each slice passed over has a reason: no `tests:`; `waits for 001-01`; `needs 009-09, which doesn't exist`; claimed. A `draft` or `done` one
   is not mentioned.
5. The claim is a push that only creates `hopper/<id>` at main's tip. Of two hoppers that try the same slice at once, one gets it, and the
   other takes the next.
6. Before each try and each review, hopper adds up the log's costs of today (local time) and the caps of what is running. If the next cap would
   go over `max_usd_per_day`, it starts nothing more and says so. With a limit of 10.00 and 8.00 used, a cap of 2.00 still starts; with 8.01 it doesn't.
7. A run that ended without a reported cost counts as its cap. Two hoppers that start at the same moment can't both use the last of the limit.
8. The log is `hopper/log.jsonl` in the repository's shared `.git` folder: one line per event, with time, slice, what, try, cost and reason. It
   is never committed, and a line that can't be read is skipped and counted, not a crash.

## Notes

- Slices are read from `docs/specs/` only, as jig does without a `.jig/projects` file. A repo with several projects isn't supported.
- Four more reasons to pass a slice over, as each would cost a try or build the wrong thing: main has no file that `tests:` names, `needs:` is there but
  empty, two slices have the same id, or another hopper on this computer has it.
- hopper reads main in a repository of its own, `hopper/repo.git` in the shared `.git` folder, which takes over the remote and the login from the owner's
  repository. So nothing of the owner's changes. The first run downloads the whole history.
- `HOPPER_BRANCH` in the environment names a branch that takes the place of main, for a pilot. A branch `hopper/…` is refused, as hopper pushes to those.
- `servo.json` has to name `hopper/**` in `workers`. Without that, servo doesn't hold a worker to its rules.
- Before the claim, hopper runs `servo check --static` on main itself and asks GitHub whether the login may push. Both are free, and find a wrong
  `servo.json`, a missing servo or a missing login before anything is spent.
- Lines of the log that can't be read are counted and shown. If only the start or only the end of a run can be read, its cost counts, or its cap. If
  neither can, nothing of it is in the sum: hopper writes the start before the worker, so one that was cut off there never had a worker.
- `minutes` is time on the clock. A worker that was held up because the computer slept is stopped when it wakes up.
- If the login that runs hopper isn't one of the `owners` in `servo.json`, it says so at the start, as `servo review` would refuse after the paid work.
