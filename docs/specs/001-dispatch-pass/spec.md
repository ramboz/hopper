---
status: draft
---

# 001: Dispatch pass

## Problem

jig v3 and servo v1 leave loops, sessions and scheduling to the host, and both rule out
an orchestration layer. Nothing chooses the next ready slice, stops two workers taking
the same one, checks it is safe to run unattended, and starts the run. Today a person
does each step by hand.

## In scope

One dispatch pass, started by a person or a host schedule: choose the next ready slice,
check it with servo, claim it, launch the command servo prints, record the outcome, and
exit. One slice per pass, on one of three hosts (Claude Code, Codex, GitHub Copilot CLI;
no Codex worker in v0, see the release plan), a local git worktree as the sandbox.

## Not in scope

- Running or supervising the agent loop, judging outcomes, changing a slice's `status:`,
  approving anything, opening or merging pull requests
  ([ADR-0001](../../decisions/adr-0001-hopper-boundaries.md)).
- Scheduling: a host schedule calls hopper (a recipe comes in a later spec).
- Reclaiming stale claims, budget allocation, several workers, other hosts, sandbox
  backends (see the [release plan](../../releases/hopper-v0.md) cutline).

## Depends on

- jig v3: `jig status --json` (in progress). Needed by 001-01 and 001-03.
- servo v1: `servo ready check` taking a jig v3 slice, a spend ceiling enforced by
  `servo ready launch`, a refusal to relaunch a goal that stalled with nothing changed,
  and `PEGBOARD_UNATTENDED=1` in the launch command (in progress). Needed by 001-03.
- 001-02 depends on neither; build it first.

## Open questions

- How does a pass learn that its launched run ended, and how, without supervising it?
  (The release plan's spike.)
- Should `hopper run --once` wait for the launched command to exit, or start it
  detached and record only that it started? Slice 001-03 builds the waiting form (the
  pass records the exit code); the owner may still choose detached.
- Settled: a pass's run id comes from servo. `ready launch` makes it and prints
  `env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=<id> <command>`, and its ledger's
  `launch` entry records `run_id` and `goal` (`ready check --slice` defaults `goal` to
  the slice id). hopper keeps the prefix and reads the id from it (slice 001-03, ACs
  12-13; servo branch `claude/v1-factory-gaps`, not yet merged into `v1-poc`).

## Slices

- [001-01: Choose the next slice](slice-01-next.md)
- [001-02: Claim a slice with a branch push](slice-02-claim.md)
- [001-03: Check, claim, launch and record one pass](slice-03-run-once.md)
