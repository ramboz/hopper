---
status: accepted
---

# ADR-0010: a worker may be Copilot, in walls that hopper makes

Accepted by the owner on 2027-01-01, who had said: "workers should be copilot as well".

## Context

The owner wants workers on GitHub Copilot CLI as well. ADR-0004 allows Claude Code only, as its walls are those of Claude Code's sandbox.

**What is at stake:** Copilot's login is a GitHub login, and Claude Code's is not. A worker that gets out could push, merge, and set servo's status itself.

Tried on 2027-01-01 with Copilot CLI 1.0.129 on macOS 27.2, a stand-in for the model, and the attempts of `bench/walls/`:

| Walls | Result |
|---|---|
| Copilot's own sandbox | A command can read the environment of other programs, where logins may lie |
| hopper's own, with `sandbox-exec`, around Copilot's shell only | Two ways out, found by a fresh agent and by the trial: Copilot runs its own `git` outside, and that `git` ran a worker's program. And a command could read other terminals |
| The same, closed, and around that `git` too | Both are shut. A command can still list the names of all files, but not read them, as with Claude Code. It can change `.claude/`, `.mcp.json` and `.github/` in the clone, which hopper never pushes |

Tests, commits, local ports and jig worked inside. **Not known:** whether the login works from the worker's own home, whether a project can choose the model, how the limit on spending ends a run,
and what a real model makes of these walls.

## Decision

1. `"worker": "copilot"` in main's `hopper.json` has Copilot build, for all tries of a slice. Without it, Claude Code does.
2. hopper makes the walls around Copilot's shell and its `git`. Before each run, it tries for free that they hold, and starts no worker if they don't.
3. Copilot's file tools run outside these walls. Only Copilot's own rules hold them to the clone.
4. Copilot gets no tool that uses its GitHub login, and never `--allow-all`.
5. `bench/walls/` has to pass with Copilot, free and once with a real model, before a project can turn it on. The attempts above are added to it. Only the limits in the last row of the table may remain.
6. Limits stay in dollars: GitHub counts one AI credit as $0.01. Copilot takes no limit below $0.30, and its last answer may go past it, and so past the day's limit. A run whose cost isn't known counts as its limit.
7. `local_servers` works as in ADR-0006. `hosts` and `test_environment` are refused with Copilot at first.
8. servo's review stays with Claude Code.
9. `hopper/` may have 1,850 lines. It has 1,642. That about 180 more are needed is a guess.

## Options rejected

- **Copilot's own sandbox.** Less code, but see the table.
- **Both sandboxes.** macOS starts none inside another.
- **Copilot in place of Claude Code.** The owner asked for both.

## Changes

Points 3 and 4 of ADR-0004, and its "Workers are Claude Code only". Its reasons for walls, and its other points, hold.

**What this gives up:** the walls for the file tools are weaker than those for the shell. A mistake of Copilot's there would open the owner's files. And a command that names a path outside, such as `/etc/hosts`, is refused, which costs a worker some detours.
