---
status: done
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
   - `jig` is there, but older or without a version that can be read: ``the plugin that was found is jig 2.18.1, and hopper needs jig, version 3 or later``. Without a readable version, only its name stands there.
     Of several installed ones, the one that was updated last is named.
   - `$HOPPER_JIG` names a folder with another plugin, such as `jig-v3`: the same words with that one's name and version. Installed plugins with other names aren't looked at, so with only `jig-v3` installed, none is.
4. **A plugin that is turned off in Claude Code is found too,** as today.
5. **The pages say it:** the README and the skill `hopper` name `jig`, version 3 or later, and `jig-lean` as its older name. Step 1 of the skill `setup` asks for exactly one of the two, and has `jig-v3` turned off for the project. jig 2 has
   the same name and marketplace as the new one, so for `jig` it says that the old marketplace has to be removed, which takes jig 2 out of all of the user's projects, and that this is the user's to do.
   The README's commands for installing stay as they are in this slice.

The packages in `hosts/` have the same files, as always. `hopper/` keeps its limit of 1650 lines.
Some tests in `tests/` expect the old words, and change with this slice.

## Notes

- A version can be read if it is a text of three numbers with dots, with or without `-…` or `+…` after them. `3`, `3.0`, `v3.0` and `3.x` can't, so the message gives only the name.
- hopper picks the installed entries by the name before the `@`, from any marketplace. The `plugin.json` in the folder then says whether it can be taken.
- `tests/test_setup.py::test_the_pretend_slice_has_a_spec_like_a_real_one` fails behind the walls, also without this change: it may not write to `/tmp`.
