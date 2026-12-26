---
status: done
---

# 004-04: All of them, and what is going on

## Acceptance Criteria

1. `hopper run --all` takes one slice after the other until none can be started, reading main again before each, so that a slice whose `needs:`
   were just merged is taken. It ends with one line per slice: merged, waiting for the owner, stopped at a decision, stuck, or not started and why.
2. One slice that is stuck or stopped doesn't end the run. Slices that need it are not started.
3. If hopper is killed at any point, the next `hopper run` goes on: a claim of this computer without a pushed commit is tried again, and that try counts; one
   with a pull request goes on at its check, review or merge. It starts no second pull request.
4. While one hopper works on a slice, another on the same computer leaves it alone. When the first dies, however it dies, the slice is free.
5. A claim that this computer's log doesn't know is another computer's: it is shown as such and never touched.
6. `hopper status` changes nothing and shows for each claimed, stopped or stuck slice what state it is in, its tries, its cost, its pull request and
   what will happen next; then the next slice; then what is used of the day's limit.
7. `hopper status --json` has the same as data, for gauge, and also the slices in this log that are merged or finished, with their tries and cost.
8. Exit codes: 0 when hopper did what it could, also with a slice stuck; 2 when it couldn't work (not set up, no login, no network).
9. `hopper/` has at most 1050 lines of Python, without empty lines.

## Notes

- **How it goes on (3).** Each step ends with a line in the log, and the next one is found from there. A worker that a killed hopper left behind is found by its folder, in its
  command line or as the place where it works, and stopped. Such a try counts, with its cap as the cost.
- **`hopper run`** without `--all` ends after one slice is finished, stopped or stuck. If one only has to wait, it goes on to the next.
- **`status` asks GitHub** whether the pull requests of claimed slices are still open. If it gets no answer, it shows what the log says.
- **Trouble with one slice** doesn't end the others. After it, hopper looks again at servo and the login, and ends if they are the trouble. A `setup` that
  fails, a worker that can't start and the day's limit end the run, as no other slice would do better. Each ready slice that was kept back is then named with the
  reason, and the log gets one line `{"what": "ended", "slice": null, "reason": …}`, also when hopper is stopped by a signal. After `kill -9` there is none.
- **Limits that can't work.** hopper starts nothing if `max_usd`, or twice the `max_usd` of a review, is above `max_usd_per_day`: each run would end there.
- **A review that outlives a killed hopper** keeps the lock of its slice. Until it has ended, other runs leave the slice alone. Then the review is asked for again, and servo
  answers with the verdict that it has for this commit, for nothing. The first one counts with its cap in the day's limit, as its cost is lost.
- **Work that was taken over isn't built again (3)**, also if nothing was pushed yet: hopper goes on with judging it. Only a try whose work was lost counts and is repeated.
- **A plan that was taken back** (`draft` again on main) stops its slice until it is `ready`. `status` says so.
- **What is printed** has no control characters and nothing that hides or turns text.
- **After a merge** the branch is deleted if it is still where it was. If hopper is killed between the two, or a person merges, the branch stays, and does no harm.
- **`status`** shows a merged slice only with `--json`. A slice that was given up and is free again isn't shown, but its costs are in the sum of the next try.
- **Size (9):** 900 at first, then 950 and 1050. Since spec 006 it is 1200. See the spec.
- **Two computers** that claim the same slice at the same commit: the log is what tells them apart. If hopper is killed as it pushes a claim, and another computer then
  claims that slice before main moves, both take it for theirs. The second push is refused, so nothing is lost but the cost of a try.
