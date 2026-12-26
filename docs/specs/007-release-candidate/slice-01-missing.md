---
status: ready
tests: acceptance/test_007_01.py
---

# 007-01: What is missing is said before anything is claimed

`hopper status` and the start of `hopper run` look for `servo` and jig-lean today. They also look for the rest that a worker can't start without.

"Refused" below means, for each thing that is missing:

- **`hopper run`** (also with `--all`) ends with exit code 2 and says it. Nothing is claimed on GitHub, `setup` isn't run, no worker is started and nothing is spent, also not for a slice that was left unfinished.
- **`hopper status`** shows it in a line of its own, in the same words, with all that it shows today, and ends with 0. `--json` has it in `missing`. If several things are missing, it names each.

## Acceptance Criteria

1. If the command `claude` isn't in the `PATH`, that is refused: the words have `the command claude is not found`. The same for `gh`: `the command gh is not found`. If `$HOPPER_GH` names another command, it is that
   one that is looked for and named, `/no/gh` for example. As with `$HOPPER_SERVO`, it may have options after the name.
2. A Claude Code older than 2.1.314 is refused. The words have its version, `is too old`, and `2.1.314`. hopper reads the three numbers at the start of what `claude --version` prints, and compares them as numbers:

   | `claude --version` prints | |
   |---|---|
   | `2.1.313 (Claude Code)`, `2.1.99 (Claude Code)`, `1.9.400 (Claude Code)` | too old |
   | `2.1.314 (Claude Code)`, `2.1.1000 (Claude Code)`, `2.2.0 (Claude Code)`, `3.0.0` | goes on as today |

3. If the version can't be read, that is refused too, with `the version of Claude Code can't be read`: it prints nothing, or `2.1`, or `Claude Code 2.1.339`, or it ends with another exit code than 0.
4. On another system than macOS, that is refused, and the words have `macOS`.
5. If `$HOPPER_JIG` names a folder with another plugin than `jig-lean`, by the `name` in its `.claude-plugin/plugin.json`, that is refused, and the words have the name of that plugin and `jig-lean`. If that file is no
   JSON object or has no `name`, it is refused with the words of today for a folder without a plugin.
6. With all of it in place, `missing` is empty, and both commands say and do what they did before. `hopper status` still starts no worker and doesn't run `servo` or `gh` to find out.

## Changes to tests and pages

- `test_the_status` in `tests/test_all.py` names a `gh` that isn't there. Its list gets the new line.
- The fixture `prove` in `tests/test_setup.py` writes a `plugin.json` without a name. It gets `{"name": "jig-lean"}`, as `prove.py` looks for the plugin the same way. No other test of today has to change.
- README.md and `skills/hopper/SKILL.md` say what `hopper status` shows if it isn't found. Both get the new things. README's "You need" gets the oldest version of Claude Code.
