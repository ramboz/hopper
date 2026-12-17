---
status: draft
---

# 001-03: Check, claim, launch and record one pass

`hopper run --once` runs a full pass for one slice, with Claude Code in a local
worktree, then exits.

## Acceptance Criteria

1. It chooses a slice (001-01) and runs `servo ready check` on it. Only if the verdict
   is `ready` and approved does it ask `servo ready launch` for the launch command.
2. If servo's verdict is anything else, or `servo ready launch` refuses (for example
   because the spend ceiling is reached), nothing is claimed or launched; the verdict
   or refusal and its reasons are recorded, and it exits 0.
3. Only after servo gives a launch command does it claim the slice (001-02). If the
   claim fails because another pass holds it, nothing is launched and the pass is
   recorded as `claimed-elsewhere`.
4. It runs exactly the command servo printed, in a new git worktree on the claim branch,
   with `PEGBOARD_UNATTENDED=1` in its environment (whether or not servo's command
   already sets it).
5. Each pass appends one JSON line to `.hopper/passes.jsonl` with the time, slice id,
   servo verdict, claim branch (or none), the command launched (or none), and its exit
   code when known.
6. It never pushes to the default branch, never opens, approves or merges a pull
   request, and never changes a slice's `status:`. A test with a local bare remote shows
   the default branch unchanged after a pass.
7. It handles at most one slice per invocation, then exits.
