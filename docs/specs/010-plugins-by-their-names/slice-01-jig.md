---
status: ready
tests: acceptance/test_010_01.py
needs: 009-02
---

# 010-01: jig under its plain name

## Acceptance Criteria

1. **hopper takes the plugin `jig` from version 3 on,** its betas too, and `jig-lean` in any version. This goes for the folder in `$HOPPER_JIG` and for an installed plugin.

   | `name` and `version` in `.claude-plugin/plugin.json` | |
   |---|---|
   | `jig` 3.0.0-beta.18, 3.0.0, 4.1.0, 10.0.0 | taken |
   | `jig` 2.18.1, 2.99.0 | refused |
   | `jig` without a version, or with `""`, `"x"`, `3` as a number | refused |
   | `jig-lean` 3.0.0-beta.17, or without a version | taken, as today |
   | `jig-v3` 3.0.0-beta.16 | refused, as today |

2. **Of the installed ones, the one that was updated last counts, among those that hopper can take.** A `jig` 2 that was updated later changes nothing, and neither does an entry whose folder is gone.
3. **If there is none, `run` stops and `status` says so,** before anything is claimed:
   - nothing with these names is installed, or `$HOPPER_JIG` names a folder without a plugin:
     ``the plugin jig, version 3 or later, is not installed in Claude Code, and $HOPPER_JIG names no folder with it``
   - only another or an older one was found, installed or in `$HOPPER_JIG`: ``the plugin that was found is jig 2.18.1, and hopper needs jig, version 3 or later``. If it has no version that can be read, only
     its name stands there.
4. **A plugin that is turned off in Claude Code is found too,** as today.
5. **The pages say it:** the README and the skill `hopper` name `jig`, version 3 or later, and `jig-lean` as its older name. Step 1 of the skill `setup` asks for exactly one of the two, and has jig 2, `jig-v3`
   and a second one turned off for the project. The README's commands for installing stay as they are.

The packages in `hosts/` have the same files, as always. `hopper/` keeps its limit of 1650 lines.
Some tests in `tests/` expect the old words, and change with this slice.
