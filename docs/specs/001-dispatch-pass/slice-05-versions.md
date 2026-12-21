---
status: ready
---

# 001-05: Compare the worker's jig and servo with the repo's pins

Before it asks servo for a launch command, `hopper run --once` compares the jig and servo
plugins the worker will load with the versions the target repo pins, and refuses the pass
when they differ (owner, 2026-12-21: "Ready, refuse"). Without it a paid run can follow one version's rules and then fail CI,
which checks with another (seen in two runs in a row).

## Where the two versions come from

- **Pin:** `.claude/settings.json` at the tip of the remote's default branch, which is what
  the worker's worktree will hold. A plugin counts when it is turned on in
  `enabledPlugins`, its name is `jig` or `servo` with or without a `-vN` suffix, and its
  marketplace in `extraKnownMarketplaces` has a `source.ref`.
- **Installed:** the host's own `plugin list --json` (Claude Code and Copilot CLI both have
  it; it calls no model), run in the worker's environment. Not `$HOPPER_JIG` or
  `$HOPPER_SERVO`: those are the copies hopper calls, not the ones the worker loads.
- Claude Code can hold several installs of one plugin. Which one a new worktree gets was
  seen to change with the setup (2.1.339), so every install that could apply is compared:
  the user-level one, and any made for this clone. Installs made for other folders are
  ignored.

## Acceptance Criteria

1. With `--host claude` and with `--host copilot`, when an installed version differs from
   its pin, the pass asks servo for nothing, claims nothing and launches nothing. It prints
   and records one reason for each differing plugin, naming the plugin, the installed
   version, the pinned one and the host, then exits 2. The outcome is `launch-refused` and
   `slice` is null.
2. A leading `v` in the pin does not count: `v3.0.0-beta.13` matches `3.0.0-beta.13`.
3. For Claude Code, an install made for another folder changes nothing, and one install
   that could apply and differs is enough to refuse. When the host says it reads the plugin
   from a folder (`folderVersion`), that version is the one compared.
4. A pinned plugin that the host does not have installed is refused as in AC 1, saying so.
5. When nothing is pinned (no settings file, no such plugin turned on, or no `ref`), the
   pass goes on. It prints one line saying versions were not compared, and adds nothing to
   the record.
6. When the versions cannot be compared, the pass goes on and warns, on stderr and in
   `reasons`. That covers a settings file that cannot be parsed, a `ref` that is not a
   version (a branch or a commit), and a `plugin list` that is missing, fails, takes over 30
   seconds or prints something else.
7. The comparison runs once per pass, only when a slice is ready and unclaimed, and never
   for `--host codex`, which servo refuses anyway. It changes no plugin, setting or file.
8. Tests use fake hosts and a local bare remote; no real host CLI runs in CI.
