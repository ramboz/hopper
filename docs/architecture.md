# Architecture: hopper

hopper is one of four small tools that share files, git and GitHub, never code. [jig's architecture page](https://github.com/ramboz/jig/blob/v3-lean/docs/architecture.md)
has the picture of all four. This page describes the design. What is built so far is in
[status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md).

## The way of a slice

| | Step | Who |
|---|---|---|
| 1 | The owner merges a plan: a slice with `status: ready` and `tests:`, and those tests | owner |
| 2 | Take the first ready slice that nobody has claimed, and claim it by pushing `hopper/<slice>` | hopper |
| 3 | Make a separate clone, with main as a local branch but no remote and no login, and start the worker in it | hopper |
| 4 | Build, commit and set the slice to `done`. Or stop, and add a proposed decision that says why | worker |
| 5 | Take the commits over. Refuse secrets, changes to the owner's files, and changes to `.claude/`, `.mcp.json`, `.github/`, `servo.json` or `hopper.json`. Then push, and open a draft pull request | hopper |
| 6 | Run the check `servo` on GitHub. When it passes, hopper calls `servo review`, which sets `servo-review` | servo |
| 7 | If either fails, start a second worker with the reasons. If that fails too, label the pull request `stuck` and go on | hopper |
| 8 | Merge. Only with `"merge": "auto"` on main does hopper ask GitHub to do it once both are green | owner |

[Spec 004](specs/004-unattended-run/spec.md) has the exact rules: what counts as the next slice, what is refused, and what happens when hopper is killed halfway.

## The walls

The worker may run any command in its own copy, so what holds it has to be outside. [ADR-0004](decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) has the reasons.

| The worker must not | What stops it |
|---|---|
| read your logins, keys or other files | Claude Code's sandbox for commands, and rules that hold the file tools to the clone |
| reach a host that isn't listed | the sandbox; `hosts` in `hopper.json` is empty by default |
| push, or open or merge a pull request | its clone has no remote, and it has no login |
| run your hooks, servers, connectors or memory | it starts without your settings |
| change its own rules | the project's own `.claude/` and `.mcp.json` are not loaded, and a change to them is never pushed |
| spend or run without end | a cap in dollars and a time limit for each try, and a limit for each day |
| get out by asking | what isn't allowed is refused, not asked. Never `bypassPermissions`, and no start without the sandbox |

The other side of the wall is hopper, which runs with your login. It treats the clone as hostile: it runs nothing from it, git hooks and git config
included.

`bench/walls/` is to prove all this by trying to break out, with planted secrets. It is step 0 of the plan, and nothing counts as safe before it has passed.

## Files

| File | Where | What |
|---|---|---|
| `hopper.json` | the project's root, read from main | model, cap per try, limit per day, minutes, hosts, set-up command, merge |
| `servo.json` | the project's root, read from main | servo's rules, the owner's files among them |
| slices and decisions | as jig writes them | what is ready and what has been decided |
| hopper's log | the project's shared `.git` folder | one line per event, with its cost. Never committed. gauge reads it |

## Code in this repo

| Folder | What |
|---|---|
| `hopper/` | the program. Today still v0, apart from what spec 004 has added (`walls.py`). At most 700 lines when that spec is done |
| `bench/walls/` | the attempts to break out |
| `bench/lean/` | the comparison of 2026-12-25 that led to the lean version |
| `tests/` | tests with pytest |
| `skills/hopper/`, `scripts/` | v0's skill, and the scripts that package and release |
| `hosts/` | generated from `hopper/` and `skills/`; never edited by hand |

Python 3.9 or later with only the standard library, plus `git`, `gh`, `claude` and `servo`.

v0 is what `next`, `claim`, `claims`, `release` and `run --once` do today. They need jig v3 and servo v1, and spec 004 removes them.
Which earlier decisions still hold is in [decisions.md](lean/decisions.md).
