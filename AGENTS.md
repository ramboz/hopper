# hopper: agent guide

hopper is a small dispatcher for AI coding work. Each pass chooses one ready jig slice,
asks servo whether it may run unattended, claims it with a branch push, launches the
command servo prints, records the outcome, and exits. Read [README.md](README.md) for
where it sits among its sibling tools.

## Read first

| Document | Why |
|---|---|
| [docs/releases/hopper-v0.md](docs/releases/hopper-v0.md) | Release plan: appetite, no-gos, cutline (status `candidate`) |
| [docs/decisions/](docs/decisions/) | Recorded decisions. ADR-0001 sets what hopper owns and never does |
| [docs/specs/](docs/specs/) | Specs and slices in jig v3 format |

## How we build: jig v3 as a plugin

jig is installed as a plugin, never copied into this repo.

- **Claude Code:** `.claude/settings.json` declares the `jig-v3` marketplace (pinned to a
  release tag) and enables `jig-v3@jig-v3`. Trust the folder when asked, then install the
  plugin once per clone: `claude plugin install jig-v3@jig-v3 --scope project`, then
  `/reload-plugins` or start a new session. Cloud sessions ignore marketplaces declared by
  a repo: add the plugin to your claude.ai account instead.
- **GitHub Copilot CLI:**
  `copilot plugin marketplace add ramboz/jig#v3.0.0-beta.10`, then
  `copilot plugin install jig-v3@jig-v3`.
- **Codex:** `codex plugin marketplace add ramboz/jig#v3.0.0-beta.10`, then
  `codex plugin add jig-v3@jig-v3`.

Run `jig where` once to print the exact `jig` command path for your host.

The workflow (the plugin's index and skills give the details):

1. **Features:** the `spec` skill writes `docs/specs/NNN-name/` with numbered acceptance
   criteria. Then, per slice, `build` (test first, commit with `Jig-Spec: NNN-MM`), a fresh
   `review` (`Jig-Review` trailer), and `status: done`.
2. **Bugs:** the `fix` skill, with `jig teeth` proving the test fails before the fix.
3. **Decisions:** the `decide` skill, in `docs/decisions/`.
4. `jig lint` stays clean, and `jig check --turn` must print `jig check: ok` before you
   say a turn is done.
5. Only the owner moves a spec or slice from `draft` to `ready`.

CI (`.github/workflows/jig-check.yml`) runs `jig lint` and `jig check --pr` with the jig
checker fetched from ramboz/jig at a pinned commit. When upgrading jig, bump `JIG_REF`
there and the marketplace `ref` in `.claude/settings.json` together.

## Stack

Python 3, standard library only; tests with pytest. This is the working default until a
build slice says otherwise.

## Boundaries (ADR-0001)

hopper owns choosing, claiming ([ADR-0002](docs/decisions/adr-0002-claim-by-branch-push.md)),
launching and recording passes. It never runs the agent loop, judges outcomes, changes a
slice's `status:`, approves anything, merges, runs as a daemon, or depends on a
particular sandbox.

## Sibling contracts hopper relies on (in progress)

- **jig v3:** `jig status --json`, to read ready slices.
- **servo v1:** `servo ready check` taking a jig v3 slice, a spend ceiling across runs
  enforced by `ready launch`, and a refusal to relaunch a goal that stalled with nothing
  changed.
- **Unattended signal:** `PEGBOARD_UNATTENDED=1` in the environment of unattended runs,
  read by jig's and servo's Stop hooks. This is a working name, not settled.
