# hopper

> Feeds ready work to your coding agents, one item at a time.

**hopper** (noun): the funnel on a machine that feeds stock in at a steady rate.

hopper is the dispatcher on the [AI Pegboard](https://github.com/ramboz/ai-pegboard)
tool wall. It wakes on a schedule your agent host already provides, takes the next
ready slice of work, checks it is safe to run unattended, claims it, launches the run,
records what happened, and exits.

> **Status: pre-alpha.** Only `hopper claim` is built. The [release plan](docs/releases/hopper-v0.md)
> and the [first spec](docs/specs/001-dispatch-pass/spec.md) are drafts waiting for the
> owner's approval.

```sh
hopper claim 001-02            # or: python -m hopper claim 001-02 [--remote origin]
```

Run inside a clone. It creates `hopper/001-02` on the remote at the tip of the default
branch with a create-only push ([ADR-0002](docs/decisions/adr-0002-claim-by-branch-push.md)).
Exit 0 prints the branch; exit 1 prints `CLAIMED hopper/001-02` (someone holds it);
exit 2 means a bad id or a git or remote failure, and no claim.

## Where it sits

```text
TRIAGE    SHAPE     DESIGN    BUILD    PROVE    RUN       STEER
coaster   shaper    vellum    jig      servo    hopper    gauge
```

- **jig** (v3) says which slices are ready and whether finished work is proven.
- **servo** (v1) says whether a goal is safe to run unattended, caps and records spend,
  and judges the outcome.
- **The host** (Claude Code, GitHub Copilot CLI, Codex) runs the agent loop, sessions
  and schedules.
- **hopper** connects them, one pass at a time: choose, check, claim, launch, record.
- **gauge** (coming soon) reports what happened. hopper never renders anything.

## What hopper never does

- Run or supervise the agent loop. The host does that.
- Judge outcomes. servo does that.
- Change a slice's status. jig does that, through commit trailers and CI.
- Approve specs, criteria or readiness, or open, approve or merge pull requests.
- Run as a daemon or keep a database.
- Require a particular sandbox. A local git worktree is the default; isolated sandbox
  services are opt-in hardening, never a dependency.

See [ADR-0001](docs/decisions/adr-0001-hopper-boundaries.md) for the full boundary.

## Working on hopper

hopper is built with [jig v3](https://github.com/ramboz/jig) used as an installed
plugin: none of jig's code is copied into this repository. See [AGENTS.md](AGENTS.md)
for setup and workflow.
