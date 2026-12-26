---
status: ready
---

# Spec 007: towards a release candidate

## Why

hopper works in the demo, on a computer where everything is in place. On others it finds out too late what is missing: it has already claimed the slice on GitHub when Claude Code
refuses to start, and `hopper status` then gives no reason. Nothing looks at the version of Claude Code, though the walls are made of its settings, and an older one may ignore a setting that it
doesn't know. And hopper can't say which version it is itself.

This is the first of two waves. It is about safety, and about saying plainly what is wrong.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [What is missing is said before anything is claimed](slice-01-missing.md) | — |
| 02 | [An untried version of Claude Code is named](slice-02-untried.md) | 01 |
| 03 | [Fix: `status` doesn't say why a worker didn't start](slice-03-reason.md) | — |
| 04 | [`hopper --version`, and plain words for the commands of 0.1](slice-04-version.md) | 01 |

02 uses the version that 01 reads. 04 doesn't use 01, but both change the same lines of `tests/test_all.py`: built side by side, they would conflict.

## Where it ends

These don't count, and a review doesn't refuse a slice for them:

| What | Example | What happens |
|---|---|---|
| Something is there but doesn't work, or nobody is logged in | a `gh` that crashes, Claude Code without a login, a full disk | as today: `run` finds out when it needs it. After slice 03, `status` says why the worker didn't start |
| A `claude --version` that never ends | a hung disk | as today for every program: hopper gives up after 15 minutes, and that counts as not known |
| Claude Code is updated during a run | it updates itself during `run --all` | hopper looks at the start of a run, not before each worker |
| What stands after the three numbers | `2.1.340-beta.1 (Claude Code)` | counts as 2.1.340 |
| Anything else in front of the numbers | `v2.1.340`, `Claude Code 2.1.340`, a warning in the first line | not known, so `run` stops |
| A program with the right name that is another one | another `gh` | not noticed |
| The versions of servo, `gh`, git and jig-lean | a servo without `check --static` | as today: `run` stops, with servo's own words |
| Windows | | as today: hopper doesn't start there at all |
| Reasons in the log from before slice 03 | | `status` doesn't make them up |
| Other wrong words after `hopper` | `hopper nxt`, `hopper run --host claude` | as today, the general message with `usage:` |

## Stand-ins and tests

- **`tests/conftest.py` is ready for these slices**, and no worker may change it. The stand-in for `claude` answers `--version`, by default with the version that the walls were tried with, and
  `world.version("2.1.300 (Claude Code)")` sets another. That answer doesn't count as a call. hopper is started with `sys.platform` set to `darwin`, or to what `TEST_PLATFORM` names, as
  servo runs the tests on Ubuntu. So hopper has to ask `sys.platform`, when it runs and not when it is loaded.
- **The checks belong to `run` and `status`, not to `walls.command`.** `bench/walls` and `prove.py` start a worker's walls through that, and have to work with any version, on Ubuntu too.
- **A command that isn't there** is no `Traceback`, and `status` still ends with 0.

## Size

At most 1260 lines of Python in `hopper/`, without empty ones, in place of 1200. It has 1193. The acceptance tests of spec 005 hold 1260 already. The first slice that goes over 1200 changes the
number in `tests/test_all.py` (`test_the_size`) and in `docs/architecture.md`. Don't join unrelated lines to save some.

`hosts/` has copies of `hopper/`. After a change, `python3 scripts/build_host_packages.py` writes them again, and the check `packages` compares them.

## What the owner decides by merging

- **The oldest Claude Code that hopper takes is 2.1.314.** By its list of changes, that one brought the last of the settings that the walls rest on (`blockWritesOutsideWorkingDirectories`).
  The walls weren't tried with it. The other way is to take only what was tried, which is safer, but stops hopper after nearly every update. Recommended: 2.1.314.
- **With a version that wasn't tried, hopper goes on, and says so each time.** Recommended, for the same reason.
- **If the version can't be read, `run` stops.** Recommended: what isn't known is no pass.
- **`run` stops on Linux** before it claims anything. Recommended: the walls were tried on macOS only.
- **The limit goes from 1200 to 1260 lines.** Recommended: these slices need about 55, by a trial.
- **release-please also raises the version in `hopper/__init__.py`** and its copies (`.github/release-please-config.json`, in this plan). It changes nothing there until slice 04 has added the line.

## Not in scope: the second wave

- A README for somebody new: one named version of the command and the plugin, how to update and remove it, no names of branches. With it, the marketplace names the tag and not `main`.
- "From 0.1.2" in the README: commands, scheduled prompts, `HOPPER_JIG` and `HOPPER_SERVO`, old claims, the folder `.hopper/`.
- How to start hopper by launchd.
- What becomes of the packages for Codex and Copilot. The owner decides.
- A release pull request that servo can pass: today it changes `pyproject.toml` and `.github/.release-please-manifest.json`, two owner files, together with others.
- The tests on macOS on GitHub too.

## Decisions it touches

- [ADR-0004](../../decisions/adr-0004-hopper-runs-the-worker-behind-walls.md): no worker without the walls. Slice 01 makes that hold for a Claude Code that is too old. A claim is still the branch, and
  hopper still changes nobody else's.
- [Slice 006-03](../006-fewer-stops/slice-03-small-stops.md), criterion 4: `status` says what is missing in the words of `run`. That stays, for more things. Its note that found means only "the command is there" is
  replaced for Claude Code, whose version `status` now asks for.
