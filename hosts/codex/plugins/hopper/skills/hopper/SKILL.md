---
name: hopper
description: Run one hopper dispatch pass (choose, claim, launch, record, exit) and set up this host's schedule to wake hopper. Use when the user says "claim this slice", "run a hopper pass", or "wake hopper on a schedule".
---

# hopper: one dispatch pass

hopper takes one ready jig v3 slice per pass: it asks servo whether the slice may run
unattended, claims it with a branch push, launches the command servo prints, records the
outcome, and exits. It never runs the agent loop, judges outcomes, changes a slice's
`status:`, approves or merges anything, or runs as a daemon.

Run the CLI from inside a clone of the target repository. It finds jig with
`$HOPPER_JIG` (default `jig`) and servo's `ready.py` with `$HOPPER_SERVO` (default
`ready.py` on `PATH`).

```sh
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" next --verbose                                  # which slice a pass would take
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" run --once --host claude --budget-usd 5         # one pass (Copilot: --credits N)
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" claim <NNN-MM>                                  # claim one slice by hand
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" claims                                         # claim branches and what each holds
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" release <NNN-MM>                                # delete a claim that holds nothing
```

- `run --once` takes ready, unclaimed slices in jig's order and asks
  `ready.py launch` for each until one gives a command. A person must already have run
  `ready.py check` and `ready.py approve` for the slice; hopper never runs either, so an
  unapproved slice is refused and the pass moves on.
- Before asking servo, it compares the jig and servo plugins the worker will load (the
  host's `plugin list --json`) with the versions the repo pins in `.claude/settings.json`
  on its default branch. If one differs, or a pinned one is not installed, the pass stops
  with exit 2 and nothing is claimed: update the plugin, or the pin. With no pin, or a
  version it cannot read, it says so and goes on.
- It then claims the slice, writes a `started` line to `.hopper/passes.jsonl`, runs
  servo's command as-is in a new worktree under `.hopper/worktrees/`, and waits for it.
- If the run exited 0, servo recorded `pass`, and the worktree is clean with new commits
  on the claim branch, it pushes the claim branch (a normal push) and opens one draft
  pull request through GitHub's REST API (`gh api`), using the login `gh` already has
  (`$HOPPER_GH`, default `gh`). It never marks it ready, approves or merges it. Then it
  appends the pass's final line, with `publish` and `pr`.
- If the slice's status on the claim branch is not `done`, or cannot be read, it still
  publishes: the draft says so at the top, and so do the final line's `reasons`. CI may
  have skipped that slice's checks, so do not read a green draft as finished work.
- The worker does not get your whole environment: only the basics (`HOME`, `PATH`, `USER`,
  locale, `TMPDIR`, `SSH_AUTH_SOCK` and the like) and where its host keeps its sign-in. To
  pass more, such as a token or a proxy setting, list the names, never the values, in
  `$HOPPER_PASS_ENV`: `HOPPER_PASS_ENV="GH_TOKEN HTTPS_PROXY"`.
- Exit 0 for every normal outcome (launched, all refused, claimed elsewhere, nothing
  ready, nothing to publish); exit 2 for a failed push or draft, a jig or servo plugin that differs from the
  repo's pins, a bad host, servo's
  Codex refusal, a failed claim or launch, or a
  jig, git or servo error.
- `claim` exits 0 with the claim branch, 1 with `CLAIMED hopper/<NNN-MM>` (do not retry),
  or 2 with nothing claimed.
- `claims` lists each claim as `empty`, `work (N commits)` or `pr <url>` with the
  slice's jig status, and changes nothing. `release` deletes only an `empty` claim with
  no open pull request, so the slice can be taken again; it refuses work or a PR with
  exit 1. Releasing is a person's call: a pass never releases a claim.

## Waking hopper on a schedule

On Codex, use an **automation** (a scheduled Codex task). Automations need the ChatGPT
desktop app: the Codex CLI has no scheduling tool.

- **Interval:** a standalone automation runs every hour or more hours, or weekly. A shorter
  interval needs one attached to a chat: open a chat in the working folder and ask Codex to
  schedule the prompt below in that chat, every 30 minutes for example.
- **Working folder:** a clone of the target repository; point the automation at it.
- **Environment:** set `HOPPER_JIG` (the jig command, from `jig where`) and
  `HOPPER_SERVO` (servo's `ready.py`) where the automation's runs see them. The desktop
  app's runs do not get your shell's variables, so set them in the clone's
  `.codex/config.toml`; Codex reads it only when the folder is trusted:

  ```toml
  [shell_environment_policy]
  set = { HOPPER_JIG = "python3 /path/to/jig", HOPPER_SERVO = "/path/to/ready.py" }
  ```

  The paths are this machine's, so keep the file out of commits (for example in
  `.git/info/exclude`). If the worker needs a token or proxy passed on, `HOPPER_PASS_ENV`
  only names the variables: their values must be set there too, which puts a secret in
  that file, so keep it out of commits and readable only by you.
- **Prompt**, with its cap:

  ```
  Use the hopper skill to run one pass in this folder: hopper run --once --host claude --budget-usd 5. Report its exit code and the line it added to .hopper/passes.jsonl, if it added one. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where this host installed hopper, and a
  pasted install path can point at the wrong place or nowhere.

  Use `--host copilot --credits 40` instead to launch on Copilot CLI.

The automation only wakes hopper; the pass launches its worker on `--host claude` or
`--host copilot`. In v0 a pass cannot launch a Codex worker: servo refuses
`ready launch --host codex` without `--allow-codex`, which it keeps for attended runs, and
hopper never passes that flag.

One wake is one pass: the schedule repeats, hopper does not loop. Overlapping wakes are
safe: a second pass that reaches the same slice finds it claimed, and moves on or exits 0.
