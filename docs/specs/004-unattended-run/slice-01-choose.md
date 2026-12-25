---
status: ready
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
