---
status: ready
---

# Spec 007: towards a release candidate

## Why

hopper works in the demo, on a computer where everything is in place. On others it finds out too late what is missing: it has already claimed the slice on GitHub when Claude Code
refuses to start, and `hopper status` then gives no reason. Nothing looks at the version of Claude Code, though the walls are made of its settings, and an older one may ignore a setting that it
doesn't know. And hopper can't say which version it is itself.

Worst of all, it says `merge it` of a pull request on which another check has failed, and with `"merge": "auto"` it may merge that itself. And its pull requests say so little that the owner has to open the slice and the diff to know what has changed.

This is the first of two waves. It is about safety, and about saying plainly what is wrong.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [What is missing is said before anything is claimed](slice-01-missing.md) | — |
| 02 | [An untried version of Claude Code is named](slice-02-untried.md), built and taken out again | 01 |
| 03 | [Fix: the reason is missing in `status` when a worker didn't start](slice-03-reason.md) | 01 |
| 04 | [Add `hopper --version`](slice-04-version.md). Its plain words for the commands of 0.1 were taken out again | 01 |
| 05 | [The guide for a new project closes two more ways around the tests](slice-05-guide.md) | — |
| 06 | [Fix: hopper says `merge it`, or merges, while another check fails or runs](slice-06-other-checks.md) | 03, 08 |
| 07 | [Fix: titles of pull requests that the usual check refuses](slice-07-titles.md) | 08 |
| 08 | [Add pull request descriptions that explain the change](slice-08-descriptions.md) | — |

06 to 08 were planned after 01 was built, and while 02 to 05 were. 06 and 07 wait for 08, so that their pull requests explain themselves already.

02 uses the version that 01 reads. 03 and 04 don't use 01, but would conflict with it if they were built side by side: 03 in the imports of `hopper/run.py`, 04 in `tests/test_all.py`. 06 waits for 03 for the same reason: both
change the imports of `hopper/run.py`. In `hopper/` and `tests/` 08 shares files with others, but no lines: this was tried by merging the trials.

## Where it ends

These don't count, and a review doesn't refuse a slice for them:

| What | Example | What happens |
|---|---|---|
| Something is there but doesn't work, or nobody is logged in | a `gh` that crashes, Claude Code without a login, a full disk | as today: `run` finds out when it needs it. After slice 03, `status` says why the worker didn't start |
| A `claude --version` that never ends | a hung disk | hopper gives up after a minute, and that counts as not known |
| Claude Code is updated during a run | it updates itself during `run --all` | hopper looks at the start of a run, not before each worker |
| What stands after the three numbers | `2.1.340-beta.1 (Claude Code)` | counts as 2.1.340 |
| Anything else in front of the numbers | `v2.1.340`, `Claude Code 2.1.340`, a warning in the first line | not known, so `run` stops |
| A program with the right name that is another one | another `gh` | not noticed |
| The versions of servo, `gh`, git and jig-lean | a servo without `check --static` | as today: `run` stops, with servo's own words |
| Two jobs with the same name in one workflow, or one workflow that runs for two events | `test` fails for the push and passes later for the pull request | only the newer one counts, as GitHub's answer doesn't tell them apart |
| A check that GitHub doesn't list yet, or a workflow that couldn't start | a mistake in a workflow's file | not seen. With `auto`, the second look catches one that comes a moment late |
| A check that never ends, or fails for good | a job that waits for an approval | `auto` doesn't merge. The owner does, or ends it |
| A login that may not read checks | a token with few rights | GitHub doesn't say how the checks are, so the owner looks, and `auto` never merges |
| The title of a pull request that stopped at a decision | `stopped at a decision: …` | the check for titles refuses it, as today. There is nothing to merge |
| What GitHub draws in a description | a formula, a diagram, a tag of another program | shown as GitHub shows it (08) |
| A mark that Python counts as visible though a page may not show it | a variation selector after a letter | stays in the description (08) |
| A description that is wrong, too long for its purpose, or lacks a heading | "all is tested" | it is shown as it is, as the worker's own word (08). servo judges the code, not the text |
| A secret in a description | a key that a test printed | hopper doesn't look for one, as in a reason today. A worker has no login for GitHub, and its walls keep it out of the owner's home |
| Windows | | as today: hopper doesn't start there at all |
| Reasons in the log from before slice 03 | | `status` doesn't make them up |
| Other wrong words after `hopper` | `hopper nxt`, `hopper run --host claude` | as today, the general message with `usage:` |

## Stand-ins and tests

- **`tests/conftest.py` is ready for these slices**, and no worker may change it. The stand-in for `claude` answers `--version`, by default with the version that the walls were tried with, and
  `world.version("2.1.300 (Claude Code)")` sets another. That answer doesn't count as a call. hopper is started with `sys.platform` set to `darwin`, or to what `TEST_PLATFORM` names, as
  servo runs the tests on Ubuntu. So hopper has to ask `sys.platform`, when it runs and not when it is loaded.
- **The checks belong to `run` and `status`, not to `walls.command`.** `bench/walls` and `prove.py` start a worker's walls through that, and have to work with any version, on Ubuntu too.
- **`gh pr view … --json statusCheckRollup`** is answered by the stand-in for `gh`: all is well, unless `world.others("answer.append(check('test', 'FAILURE'))")` says something else. That question is no call, so the tests that count
  hopper's calls stay as they are. Keep the question for the job `servo` as it is.
- **A command that isn't there** is no `Traceback`, and `status` still ends with 0.

## Size

At most 1400 lines of Python in `hopper/`, without empty ones. The owner decided on 1300 on 26 December 2026, when this spec had five slices, and on 1400 with [spec 008](../008-a-browser/spec.md). It has 1223 with 01 built. By a trial,
02 to 08 end with 1336: 02 to 05 need about 25, and 06 to 08 about 88. The acceptance tests of spec 005 hold 1400 already. The first slice that goes over 1300 changes the number to 1400 in `tests/test_all.py` (`test_the_size`), in
`docs/architecture.md` and in `docs/product-vision.md` (under "Small"). Don't join unrelated lines to save some.

`hosts/` has copies of `hopper/`. After a change, `python3 scripts/build_host_packages.py` writes them again, and the check `packages` compares them.

## What the owner decides by merging

- **The oldest Claude Code that hopper takes is 2.1.326.** By its list of changes, the ones before it had holes in the walls: a sandbox escape (closed in 2.1.319), a command that ran outside the sandbox without a
  question (2.1.321), `claude -p` without any sandbox if its settings had a mistake, and a sandbox that could switch off during a session (2.1.323), and settings, hooks and the shared git folder of a worktree
  that weren't fully protected (2.1.325). 2.1.326 protects more folders. No later fix up to 2.1.353 names a hole that hopper's walls rest on. The walls weren't tried with 2.1.326 itself. The other way is to take only
  what was tried, which is safer, but stops hopper after nearly every update. Recommended: 2.1.326.
- **With a version that wasn't tried, hopper goes on.** That it also says so each time was taken out again on 27 December (slice 02).
- **If the version can't be read, `run` stops.** Recommended: what isn't known is no pass.
- **`run` stops on Linux** before it claims anything. Recommended: the walls were tried on macOS only.
- **A failed check beside servo's starts no new try** (06). Recommended: it can come from something that no worker may change, such as the title or an owner file, and would cost money each time.
- **With `"merge": "auto"`, any check that has failed or runs stops the merge**, also one that GitHub doesn't require (06). Recommended: nobody else looks. A project with a check that always fails has to repair it, or merge by hand.
- **hopper gets 88 lines more for 06 to 08.** They fit in the 1400 of spec 008. But 008-01 needs about 130 after them, which makes about 1466. So it needs a limit of 1500, or something else has to go. That is to be decided before 008-01 is built.
  Recommended: 1500.
- **The worker's own words stand in the pull request, and so in the merged commit** (08). hopper says that it hasn't checked them, and takes out what could do something there. Recommended: nobody else knows the choices that were made. The other way is a second, paid agent that writes it.
- **How servo and hopper work in this repo.** `servo.json` runs the tests in three parts, as one command of a worker may take 10 minutes and all of them together came close to it. Its rules get the two
  files and the option of slice 05. A worker gets 60 minutes in place of 40 (`hopper.json`). Recommended.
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
  hopper still changes nobody else's. Slice 06 adds to its point 7: both of servo's checks have to be green, and now all others too.
- [Slice 006-03](../006-fewer-stops/slice-03-small-stops.md), criterion 4: `status` says what is missing in the words of `run`. That stays, for more things. Its note that found means only "the command is there" is
  replaced for Claude Code, whose version `status` now asks for.
