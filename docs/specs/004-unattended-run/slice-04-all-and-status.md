---
status: ready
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
9. `hopper/` has at most 900 lines of Python, without empty lines.
