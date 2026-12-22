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

- Time or attention this release is worth (**proposed, for the owner to set**; the
  earlier numbers were also a proposal, not the owner's):
  - about one and a half weeks of attention (one week for spec 001, half a week for
    packaging and release);
  - product code under `hopper/`: at most about 1K non-test lines, stop and re-shape
    at 1.5K;
  - release tooling under `scripts/`, counted separately: at most about 600 non-test
    lines, stop and re-shape at 900 (servo's equivalent scripts are about 1.1K; hopper
    needs fewer surfaces);
  - not counted: tests, generated host packages under `hosts/`, workflow and manifest
    files, and skill text.
- Fixed constraints: one pass per invocation, then exit; three hosts, Claude Code,
  Codex and GitHub Copilot CLI, each able to install hopper and to wake it on a
  schedule; a local git worktree as the only sandbox; Python 3 standard library
  (3.9 floor, as servo); jig v3 used as an installed plugin; CI and release the same
  way as servo v1 (release-please, per-host packages and zips).
- Known v0 limit: a pass never launches a Codex worker. servo v1 refuses
  `ready launch --host codex` unless `--allow-codex`, which it reserves for attended
  runs; hopper runs unattended, so it never passes that flag and reports the refusal.
  Codex can still be the host that wakes hopper.
- Variable scope: the wake-up recipe, reclaiming stale claims, budget allocation.

## Solution Outline

- Proposed shape: a small CLI. `hopper next` reports the slice a pass would take,
  `hopper claim` takes it with a create-only branch push (ADR-0002), and
  `hopper run --once --host claude|copilot|codex` chains choose, servo check, servo
  launch, claim and launch, publishes a run servo passed as a draft pull request
  ([ADR-0003](../decisions/adr-0003-publish-passed-runs-as-drafts.md)), and
  records each pass. It installs as a plugin on each of the three hosts, released like
  servo.
- Main user-facing path: the owner marks slices `ready`; a host schedule (or the owner
  by hand) runs `hopper run --once`; a capped agent run starts on the claim branch;
  jig's and servo's checks decide whether the work is proven; a passed run ends as a
  draft pull request; the owner reviews and merges.
- Important non-goals: see No-Gos and [ADR-0001](../decisions/adr-0001-hopper-boundaries.md).

### Vertical Scopes (delivery order)

Ordered thinnest-demoable-path-first. Each scope must deliver end-to-end,
demoable value on its own (not "just the data model" / "just the parser").

1. Dry run: `hopper next` on a real jig v3 repo names the slice a pass would take, and
   why the others were skipped (spec 001-01).
2. Safe claim: two `hopper claim` calls for the same slice against one remote, and
   exactly one wins (spec 001-02).
3. One unattended pass: `hopper run --once` takes a ready slice from choice to a capped
   run on its claim branch, with the pass recorded (spec 001-03), and a run servo passed
   ends as a draft pull request (spec 001-04).
4. Waking on a schedule: a documented recipe per host that calls `hopper run --once`
   (Claude Code Routines or `/loop`, Copilot CLI `/every`, Codex automations), plus a
   rule for reclaiming stale claims ([spec 003](../specs/003-wake-and-reclaim/spec.md), draft).
5. Installable and released: host packages for Claude Code, Codex and Copilot CLI
   generated from one source, CI like servo's, and release-please with one zip per host
   (spec 002).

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
  - approve or merge pull requests, open any but the draft for a run servo passed
    (owner, 2026-12-19, ADR-0003), or push to the default branch;
  - run as a daemon, keep a database, or keep any state outside git and its own
    append-only pass record;
  - require a particular sandbox (isolated sandbox services stay opt-in, later);
  - support more than one worker or more than one repository;
  - launch a Codex worker (servo reserves Codex launches for attended runs).

## Cutline

### Include

| Item | Evidence | Rationale |
|---|---|---|
| Scopes 1-3 (spec 001) | Field steps from the attended pilot | The smallest pass that runs unattended end to end |
| Scope 5: packaging, CI and release (spec 002) | servo v1 and shaper already ship this way | Owner decision (2026-12-17): consistent with the siblings in the first release |
| Three hosts (Claude Code, Codex, Copilot CLI) | servo v1 supports the same three | Owner decision (2026-12-17); Codex as a worker stays out (see Appetite) |

### Defer

| Item | Evidence | Rationale |
|---|---|---|
| Scope 4: scheduled wake-up recipe and stale-claim reclaim | None yet | Needs scope 3 working first; a person can run the pass until then |
| Budget allocation across items within servo's ceiling | servo v1 is adding the ceiling itself | Owner decision: servo records spend and enforces the ceiling, at least in part |
| Several workers, opt-in sandbox backends | None yet | Each multiplies the failure modes; wait for v0 evidence |
| Multi-repo projects: a central workspace repo holds the docs (specs, ADRs, bugs) and slices change one or more code repos | Owner has such projects (2026-12-18) | **Fast follow after v0** (owner). Settled by the owner (2026-12-18): the claim goes in the workspace repo, and a slice names its target repos in its frontmatter, as jig slices carry other metadata. Still open: one worktree per target repo, and cross-repo `Jig-Spec` trailers, reviews and done flips, which the owner wants a dedicated jig session to work out while jig v3 is in beta |
| One scheduler choosing across several projects | Owner question (2026-12-18) | v0 runs one schedule per project, each capped by its own servo ledger; a cross-project picker (shared priority, a total spend cap, a concurrency limit) needs its own decision once v0 shows the per-project setup hurts |
| A Codex worker | servo refuses unattended Codex launches | Needs a native Codex spend cap in servo first |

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
  slices 001-01 to 001-04 (001-01 to 001-03 `done`, 001-04 `draft`);
  [spec 002](../specs/002-packaging-release/spec.md), slices 002-01 to 002-03 (`draft`).
- New JIG work: scope 4 is drafted as [spec 003](../specs/003-wake-and-reclaim/spec.md)
  (list claims, release an empty claim, wake recipes checked on each host), for the owner.
- Patch-ready instructions, if any: none.
- Non-mutating notes: build 001-02 first; it depends on no sibling contract. Spec 002
  depends on no sibling contract either.

### Architecture appetite

A leanness ceiling jig reads before drafting specs. Appetite / no-gos /
spike pointer only — shaper never names an ADR, module boundary, mechanism,
or design; jig decides those. This is the prospective half; jig's
leanness/YAGNI review lens is the retrospective complement, enforced at jig
review — not here.

- Investment posture (upper bound — "at most", never "at least"): at most one small
  CLI with plain functions and tests, plus lean release tooling adapted from servo; no
  plugin system of its own, no framework, no service.
- Over-investment no-gos (over-builds to refuse): a backend abstraction for sandboxes or
  hosts before a second one exists; a queue or state store; any UI.
- Spike (architectural risk to retire early): how a pass learns that its launched run
  ended, and how, without supervising it. Answered by ADR-0003 (2026-12-19).

## Release-Check Criteria

- Before this release can ship: `hopper run --once` ran unattended for at least three
  different slices of one repo, with no slice claimed twice, no push to the default
  branch, servo recording each run's spend, and every outcome in the pass record.
  hopper installs from its release zip or marketplace on Claude Code, Codex and Copilot
  CLI, and each host's wake recipe has started at least one pass.
- Evidence to inspect: the repo's `hopper/*` branches, `.hopper/passes.jsonl`, servo's
  spend ledger, and the `jig-check` results on the resulting pull requests.
- Known missing signals: none for whether a run finished (ADR-0003 answers the spike:
  the pass waits for the command and reads servo's result for the run).
