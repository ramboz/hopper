---
status: Proposed
---

# ADR-0001: hopper is a separate, small dispatcher that launches work and nothing else

## Status

Proposed (2026-12-17).

Already settled by the owner on 2026-12-17: hopper is its own project, not part of
gauge, which stays a read-only reporting dashboard. Isolated sandboxes are optional,
opt-in hardening. servo v1 records spend and enforces a ceiling across runs, at least
in part. The boundary list in the Decision is proposed.

Changed on 2026-12-19 by [ADR-0003](adr-0003-publish-passed-runs-as-drafts.md): hopper
also publishes a run servo passed, as a draft pull request. The list below includes it.

## Context

jig v3 and servo v1 both hand loops, sessions, worktrees and scheduling to the host:

- jig-v3's release plan lists "Build a new harness, runner or orchestration layer" as a
  no-go;
- servo v1 removed its loop driver, discovery heartbeat and `campaign` coordinator, and
  states that nothing in servo schedules.

That leaves four jobs without an owner: choosing the next ready slice, stopping two
workers taking the same slice, launching an unattended run, and splitting budget across
items. servo's old `campaign` did these inside servo and grew with the runtime around
it, which is part of why the v1 rebuild removed it.

## Options considered

### Option A: a separate, small project (chosen)

One job, one set of credentials, its own size limit. Each sibling tool keeps its own
boundary.

### Option B: put dispatch in gauge

Rejected. gauge reports; dispatching needs push and launch credentials and spends
money. One tool doing both would carry the dispatcher's risk into the dashboard, which
should be safe to run with read-only access. The owner wants gauge as the reporting
dashboard.

### Option C: put it back in servo

Rejected. servo v1 removed `campaign` and keeps only evaluation, readiness and spend.

### Option D: put it in jig v3

Rejected. jig-v3's release plan rules out an orchestration layer, and jig v3 keeps a
hard line budget.

### Option E: host recipes only, no code

Rejected as the whole answer. Choosing and claiming must be deterministic and tested,
not left to an agent remembering steps. Recipes still cover how each host wakes hopper.

## Decision

We will build hopper as a separate project. Each pass chooses one ready slice, asks
servo whether it may run unattended, claims it (ADR-0002), launches the command servo
prints, records the outcome, and exits.

hopper owns choosing, claiming, launching and recording passes, and publishing a passed
run as a draft pull request (ADR-0003); later, splitting budget across items within
servo's ceiling, and reclaiming stale claims.

hopper never:

- runs, supervises or resumes the agent loop (the host does);
- judges outcomes (servo does);
- changes a slice's `status:` (jig does, through trailers and CI);
- approves specs, criteria or readiness, or approves or merges pull requests; the only
  one it opens is the draft for a run servo passed (ADR-0003);
- runs as a daemon or keeps a database;
- requires a particular sandbox (a local worktree is the default; isolated sandbox
  services are opt-in).

## Consequences

- Easier: each tool keeps one job, hopper can stay small, and gauge can run read-only.
- Harder: hopper depends on unreleased parts of two betas (`jig status --json`; servo's
  slice input, spend ceiling, stall refusal and unattended signal), and breaks if those
  contracts move.
- Given up: re-planning inside a run. The host's loop owns everything inside a run.

## Assumptions

- Hosts keep providing loops, schedules and sessions natively.
- jig v3 and servo v1 keep their no-orchestration boundaries.
- A pass that runs and exits is enough; no long-running coordinator is needed.
