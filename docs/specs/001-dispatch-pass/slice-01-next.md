---
status: draft
---

# 001-01: Choose the next slice

`hopper next` reports which slice a pass would take, and why, without changing anything.

## Acceptance Criteria

1. With one `ready` slice and no claim branch for it, `hopper next` prints that slice's
   id and file path and exits 0.
2. With no `ready` slice, it prints `hopper: nothing ready` and exits 0.
3. `draft` and `done` slices are never chosen.
4. A slice whose claim branch (`hopper/<NNN-MM>`, ADR-0002) exists on the remote is
   skipped, and `--verbose` lists it as claimed.
5. Among several eligible slices it takes the first in `jig status --json` order, and
   the same input always gives the same choice.
6. If `jig` can't be found, `jig status --json` fails, or its output can't be parsed,
   hopper exits 2 with a message naming the cause, and chooses nothing.
7. It creates no branch, file or commit, and writes nothing to the remote.
