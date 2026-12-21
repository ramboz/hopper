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
check it with servo, claim it, launch the command servo prints, publish a passed run as a
draft pull request, record the outcome, and exit. One slice per pass, on one of three
hosts (Claude Code, Codex, GitHub Copilot CLI; no Codex worker in v0, see the release
plan), a local git worktree as the sandbox.

## Not in scope

- Running or supervising the agent loop, judging outcomes, changing a slice's `status:`,
  approving anything, merging pull requests, or opening any but the draft for a passed run
  ([ADR-0001](../../decisions/adr-0001-hopper-boundaries.md),
  [ADR-0003](../../decisions/adr-0003-publish-passed-runs-as-drafts.md)).
- Scheduling: a host schedule calls hopper (a recipe comes in a later spec).
- Reclaiming stale claims, budget allocation, several workers, other hosts, sandbox
  backends (see the [release plan](../../releases/hopper-v0.md) cutline).

## Depends on

- jig v3: `jig status --json` (in progress). Needed by 001-01 and 001-03.
- servo v1: `servo ready check` taking a jig v3 slice, a spend ceiling enforced by
  `servo ready launch`, a refusal to relaunch a goal that stalled with nothing changed,
  and `PEGBOARD_UNATTENDED=1` in the launch command (in progress). Needed by 001-03.
- 001-02 depends on neither; build it first.
- 001-04 needs 001-03, servo's `ready.py spend status` reporting each run's `end`, and
  `gh` logged in to an account that can open pull requests on the target repo.
- 001-05 needs 001-03 and the host's `plugin list --json`.

## Open questions

- Settled (owner, 2026-12-19: "Keep both as built"; ADR-0003): `hopper run --once` waits
  for the launched command to exit and records its exit code. For 001-04 it also reads how
  the run ended from servo's `ready.py spend status`, which reports each run's `end` by
  run id.
- Settled: a pass's run id comes from servo. `ready launch` makes it and prints
  `env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=<id> <command>`, and its ledger's
  `launch` entry records `run_id` and `goal` (`ready check --slice` defaults `goal` to
  the slice id). hopper keeps the prefix and reads the id from it (slice 001-03, ACs
  12-13; servo branch `claude/v1-factory-gaps`, not yet merged into `v1-poc`).

## Slices

- [001-01: Choose the next slice](slice-01-next.md)
- [001-02: Claim a slice with a branch push](slice-02-claim.md)
- [001-03: Check, claim, launch and record one pass](slice-03-run-once.md)
- [001-04: Publish a passed run as a draft pull request](slice-04-publish.md)
- [001-05: Compare the worker's jig and servo with the repo's pins](slice-05-versions.md)
