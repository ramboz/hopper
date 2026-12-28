---
status: ready
---

# Spec 010: hopper finds jig and servo as plugins

## Why

The owner wants the plugins to have their plain names: `jig` instead of `jig-lean`, and a new small plugin `servo` that brings the program along. hopper looks for a plugin `jig-lean` only, and for
servo only in the `PATH`. So it has to know the new names before anybody can use them. jig's part is [its spec 002](https://github.com/ramboz/jig/tree/v3-lean/docs/specs), servo's is
[its spec 058](https://github.com/ramboz/servo/tree/v1-lean/docs/specs).

There are older plugins with the same names: `jig` 2 and `servo` 0.x, which work differently. hopper must never take one of them.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [jig under its plain name](slice-01-jig.md) | 009-02, which changes the same step of the skill `setup` |
| 02 | [servo from its plugin](slice-02-servo.md) | 010-01, which has the search that this one uses again |

Neither waits for jig or servo: until their plugins are out, all goes on as today.

## Chosen here

- **`jig-lean` goes on working,** in every version. Nobody has to change on a certain day.
- **The version and the name are read from the plugin's own `plugin.json`,** not from the list that Claude Code keeps: that is what `$HOPPER_JIG` has too.
- **For servo, `$HOPPER_SERVO` and a `servo` in the `PATH` come before the plugin.** Who has set one of them up sees no change. The steps for changing over, in jig's spec, say what to take out of the `PATH`.
- **Whether a plugin is turned on doesn't count,** nor for which project it was installed. That is so today: hopper hands the folder to the worker itself.

## What doesn't count

| Case | Example | What happens |
|---|---|---|
| Another plugin with one of these names and a new enough version | `jig` 5.0 of somebody else | It is taken. For servo it also has to have the program |
| Two plugins updated in the same moment | | one of them, no matter which |
| A version in another form | `v3.0`, `3`, `3.x` | For `jig` and `servo` it isn't new enough. `jig-lean` is taken whatever its version says |
| A plugin that is updated while hopper runs | | The next question to servo may go to the new version |
| Plugins of Codex or Copilot CLI | | Not looked for, as today: a worker is Claude Code |

## After this plan

The commands in the README that install `jig-lean` stay until jig is released as `jig`. They change then, together with jig's page "try it".
