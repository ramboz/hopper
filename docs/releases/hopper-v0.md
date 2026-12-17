# Release Plan: hopper v0 — one unattended pass, end to end

## Status

`candidate`

Allowed statuses: `candidate`, `committed`, `shipping`, `shipped`, `dropped`.
Do not move a plan from `candidate` to `committed` without an explicit user
decision.

## Problem / Baseline

- Current baseline: jig v3 (branch `v3-poc`, 3.0.0-beta.10) and servo v1 (branch
  `v1-poc`, 1.0.0-beta.1) both hand loops, sessions, worktrees and scheduling to the
  host, and both rule out building an orchestration layer. jig v3 also dropped its claim
  and reservation machinery, as an accepted risk to revisit if duplicate work recurs.
- Problem this release addresses: nothing chooses the next ready slice, stops two
  workers taking the same one, checks it is safe to run unattended, and starts the run.
  A person does each step by hand, so the loop stops whenever they look away.
- Why now: both rebuilds are in beta, and their unattended pieces (a spend ceiling
  across runs, a refusal to relaunch a stalled goal, an unattended signal for the Stop
  hooks) are being built now. hopper is their first consumer.

## Appetite

- Time or attention this release is worth: proposed, for the owner to set: about one
  week of attention, and at most about 1K non-test lines (stop and re-shape at 1.5K).
- Fixed constraints: one pass per invocation, then exit; Claude Code as the only host;
  a local git worktree as the only sandbox; Python 3 standard library; jig v3 used as
  an installed plugin.
- Variable scope: the wake-up recipe, reclaiming stale claims, budget allocation.

## Solution Outline

- Proposed shape: a small CLI. `hopper next` reports the slice a pass would take,
  `hopper claim` takes it with a create-only branch push (ADR-0002), and
  `hopper run --once` chains choose, servo check, servo launch, claim and launch, and
  appends one record per pass.
- Main user-facing path: the owner marks slices `ready`; a host schedule (or the owner
  by hand) runs `hopper run --once`; a capped agent run starts on the claim branch;
  jig's and servo's checks decide whether the work is proven; the owner reviews and
  merges.
- Important non-goals: see No-Gos and [ADR-0001](../decisions/adr-0001-hopper-boundaries.md).

### Vertical Scopes (delivery order)

Ordered thinnest-demoable-path-first. Each scope must deliver end-to-end,
demoable value on its own (not "just the data model" / "just the parser").

1. Dry run: `hopper next` on a real jig v3 repo names the slice a pass would take, and
   why the others were skipped (spec 001-01).
2. Safe claim: two `hopper claim` calls for the same slice against one remote, and
   exactly one wins (spec 001-02).
3. One unattended pass: `hopper run --once` takes a ready slice from choice to a capped
   run on its claim branch, with the pass recorded (spec 001-03).
4. Waking on a schedule: a documented Claude Code recipe that calls
   `hopper run --once`, plus a rule for reclaiming stale claims (new spec).

## Risks / Rabbit Holes

- Risk: hopper depends on pieces of two betas that don't exist yet (`jig status --json`;
  servo's slice input, spend ceiling, stall refusal and unattended signal).
  - Why it matters: slices 001-01 and 001-03 can't pass until they land.
  - Retirement path: build 001-02 first (it needs neither), and track both contracts
    with the sessions building them.
- Risk: the steps of a real unattended pass are guessed, not observed.
  - Why it matters: hopper could automate the wrong sequence.
  - Retirement path: run one attended pilot by hand first (Risk-First below) and
    correct spec 001 from what was actually done.
- Risk: claim branches left behind by crashed or abandoned runs block their slices.
  - Why it matters: work silently stops being picked up.
  - Retirement path: `hopper next --verbose` names claimed slices now; a staleness rule
    comes in scope 4.
- Risk: jig's and servo's Stop hooks both fire on the same turn, with different caps.
  - Why it matters: a run may stop early or ask a user who isn't there.
  - Retirement path: owned by the jig v3 and servo v1 work; hopper sets the unattended
    signal and records outcomes either way.

## No-Gos

- This release will not:
  - run, supervise or resume the agent loop;
  - judge outcomes, change a slice's `status:`, or approve specs, criteria or readiness;
  - open, approve or merge pull requests, or push to the default branch;
  - run as a daemon, keep a database, or keep any state outside git and its own
    append-only pass record;
  - require a particular sandbox (isolated sandbox services stay opt-in, later);
  - support more than one host, more than one worker, or more than one repository.

## Cutline

### Include

| Item | Evidence | Rationale |
|---|---|---|
| Scopes 1-3 (spec 001) | Field steps from the attended pilot | The smallest pass that runs unattended end to end |

### Defer

| Item | Evidence | Rationale |
|---|---|---|
| Scope 4: scheduled wake-up recipe and stale-claim reclaim | None yet | Needs scope 3 working first; a person can run the pass until then |
| Budget allocation across items within servo's ceiling | servo v1 is adding the ceiling itself | Owner decision: servo records spend and enforces the ceiling, at least in part |
| Several workers, other hosts, opt-in sandbox backends, several repositories | None yet | Each multiplies the failure modes; wait for v0 evidence |

### Split

| Item | Evidence | Rationale |
|---|---|---|
| Choose, claim, launch | Each is testable alone | Slices 001-01, 001-02 and 001-03 ship separately |

### Risk-First

| Item | Evidence | Rationale |
|---|---|---|
| Attended pilot by hand: one repo with jig v3 and servo v1, 3-5 slices, one at a time, launched through `servo ready launch` | Not run yet | Write down every manual step; that list corrects spec 001 |

## JIG Handoff

- Candidate JIG specs or slices: [spec 001](../specs/001-dispatch-pass/spec.md),
  slices 001-01 to 001-03 (all `draft`).
- New JIG work to draft: scope 4 (wake-up recipe and stale-claim reclaim).
- Patch-ready instructions, if any: none.
- Non-mutating notes: build 001-02 first; it depends on no sibling contract.

### Architecture appetite

A leanness ceiling jig reads before drafting specs. Appetite / no-gos /
spike pointer only — shaper never names an ADR, module boundary, mechanism,
or design; jig decides those. This is the prospective half; jig's
leanness/YAGNI review lens is the retrospective complement, enforced at jig
review — not here.

- Investment posture (upper bound — "at most", never "at least"): at most one small
  CLI with plain functions and tests; no plugin system, no framework, no service.
- Over-investment no-gos (over-builds to refuse): a backend abstraction for sandboxes or
  hosts before a second one exists; a queue or state store; any UI.
- Spike (architectural risk to retire early): how a pass learns that its launched run
  ended, and how, without supervising it.

## Release-Check Criteria

- Before this release can ship: `hopper run --once` ran unattended for at least three
  different slices of one repo, with no slice claimed twice, no push to the default
  branch, servo recording each run's spend, and every outcome in the pass record.
- Evidence to inspect: the repo's `hopper/*` branches, `.hopper/passes.jsonl`, servo's
  spend ledger, and the `jig-check` results on the resulting pull requests.
- Known missing signals: whether launched runs finished, until the spike is answered.
