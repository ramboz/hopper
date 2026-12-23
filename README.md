# hopper

> Feeds ready work to your coding agents, one item at a time.

**hopper** (noun): the funnel on a machine that feeds stock in at a steady rate.

hopper is the dispatcher on the [AI Pegboard](https://github.com/ramboz/ai-pegboard)
tool wall. It wakes on a schedule your agent host already provides, takes the next
ready slice of work, checks it is safe to run unattended, claims it, launches the run,
records what happened, and exits.

> **Status: pre-alpha.** `hopper next`, `hopper claim`, `hopper run --once`,
> `hopper claims` and `hopper release` are built; a passed run is published as a draft
> pull request. The [release plan](docs/releases/hopper-v0.md) and the
> [first spec](docs/specs/001-dispatch-pass/spec.md) are drafts waiting for the owner's
> approval.

```sh
hopper claim 001-02            # or: python -m hopper claim 001-02 [--remote origin]
```

Run inside a clone. It creates `hopper/001-02` on the remote at the tip of the default
branch with a create-only push ([ADR-0002](docs/decisions/adr-0002-claim-by-branch-push.md)).
Exit 0 prints the branch; exit 1 prints `CLAIMED hopper/001-02` (someone holds it);
exit 2 means a bad id or a git or remote failure, and no claim.

### Stale claims

```sh
hopper claims                  # every hopper/<NNN-MM> branch, its commit and state
hopper release 001-02          # delete hopper/001-02 if it holds nothing
```

`hopper claims` prints one line per claim: `empty` (its commit is already in the
default branch), `work (N commits)`, or `pr <url>` (an open pull request from it), and
the slice's jig status. It changes nothing. `hopper release` deletes only an `empty`
claim with no open pull request, leased on the commit it checked, so `hopper next` can
offer the slice again. It refuses work or a PR with exit 1, and never touches the
default branch, the slice's `status:`, or this clone's worktree.

### The worker's jig and servo match the repo's pins

Before it asks servo for a launch, `hopper run` compares the jig and servo plugins the
worker will load with the versions the repo pins: the `ref` of their marketplace in
`.claude/settings.json` on the default branch. It reads what is installed from the host
itself (`claude plugin list --json`, `copilot plugin list --json`), not from the copies
`HOPPER_JIG` and `HOPPER_SERVO` name. On Claude Code every install that could apply to the
worker's folder must match: the user-level one and any made for this clone. A version that
differs, or a pinned plugin that is not installed, stops the pass with exit 2 before
anything is claimed or spent. With no pin, or a version it cannot read, it says so and goes
on.

### What the worker sees of your environment

`hopper run` gives the worker a short list of variables, not your whole environment, so
the tokens and session settings of whatever started hopper stay out of the run:

- `HOME`, `USER`, `LOGNAME`, `PATH`, `SHELL`, `LANG`, `LC_ALL`, `LC_CTYPE`, `TMPDIR`,
  `SSH_AUTH_SOCK`, `XDG_CONFIG_HOME`, `GH_CONFIG_DIR`, `DBUS_SESSION_BUS_ADDRESS`,
  `SERVO_LEDGER`, `SERVO_GATE_TIMEOUT` and `SERVO_CHECK_TIMEOUT`;
- for Claude Code, `CLAUDE_CONFIG_DIR`; for GitHub Copilot CLI, `COPILOT_HOME`,
  `COPILOT_GH_HOST` and `GH_HOST`;
- whatever servo's launch command sets itself.

A saved sign-in works with these. List anything else the run needs, by name and never by
value, in `HOPPER_PASS_ENV`: a sign-in that comes from a variable (`GH_TOKEN`,
`ANTHROPIC_API_KEY`), a proxy, git settings such as `GIT_SSH_COMMAND` or a commit identity
in `GIT_AUTHOR_NAME` and the like, or a variable your project's tests read. servo's check
before the launch still sees your whole environment, so tests can pass there and fail in
the worker for want of one.

```sh
HOPPER_PASS_ENV="GH_TOKEN HTTPS_PROXY" hopper run --once --host copilot --credits 40
```

This is not a sandbox: the worker still runs as you, and can read your files. That includes
your shell's startup files, so a token exported there (in `~/.zshenv`, or in the bash
profile that Copilot CLI reads for its shell commands) can still reach them.

## Install

Each host installs from this repository's marketplace files, or from a release zip
(`hopper-<host>-vX.Y.Z.zip`; the first release will be v0.1.0):

- **Claude Code:** `/plugin marketplace add ramboz/hopper`, then
  `/plugin install hopper@hopper`. From a zip: extract `hopper-claude-vX.Y.Z.zip` and
  run `claude --plugin-dir <extracted-dir>`.
- **Codex:** `codex plugin marketplace add ramboz/hopper`, then
  `codex plugin add hopper@hopper`. From a zip: extract `hopper-codex-vX.Y.Z.zip`, run
  `codex plugin marketplace add <absolute-extracted-dir>`, then
  `codex plugin add hopper@hopper`.
- **GitHub Copilot CLI:** `copilot plugin marketplace add ramboz/hopper`, then
  `copilot plugin install hopper@hopper`; or straight from the repo with
  `copilot plugin install ramboz/hopper:hosts/copilot`. From a zip: extract
  `hopper-copilot-vX.Y.Z.zip` and run `copilot plugin install <absolute-extracted-dir>`.
  Copilot CLI calls installs from a folder or a repo deprecated; to load the extracted
  folder for one session instead, run `copilot --plugin-dir <absolute-extracted-dir>`.

Each package carries the `hopper` CLI (`bin/hopper`) and one skill: how to run a pass,
and how to wake hopper on that host's schedule (Claude Code Routines or `/loop`,
Copilot CLI `/every`, Codex automations). A Codex automation can wake hopper, but in v0
a pass never launches a Codex worker: servo reserves Codex launches for attended runs.
From a clone, `python -m hopper` works too.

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
- Approve specs, criteria or readiness, or approve or merge pull requests. The only one
  it will open is a draft, for a run servo passed
  ([ADR-0003](docs/decisions/adr-0003-publish-passed-runs-as-drafts.md), slice 001-04).
- Run as a daemon or keep a database.
- Require a particular sandbox. A local git worktree is the default; isolated sandbox
  services are opt-in hardening, never a dependency.

See [ADR-0001](docs/decisions/adr-0001-hopper-boundaries.md) for the full boundary.

## Working on hopper

hopper is built with [jig v3](https://github.com/ramboz/jig) used as an installed
plugin: none of jig's code is copied into this repository. See [AGENTS.md](AGENTS.md)
for setup, workflow and the release flow.
