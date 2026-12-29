---
status: done
tests: acceptance/test_010_02.py
needs: 010-01
---

# 010-02: servo from its plugin

servo's new plugin is called `servo`, and has the program as `bin/servo` in its folder.

## Acceptance Criteria

1. **hopper looks for servo in this order:** what `$HOPPER_SERVO` names; the command `servo` in the `PATH`; `bin/servo` of the installed plugin `servo`. The first one that is there is used, for the check and for
   the review. Its folder may have a space in its name.
2. **It takes the plugin `servo` from version 1 on,** its betas too, if it has a `bin/servo` that can be run. Of several, it takes the one that was updated last.

   | `name` and `version` in `.claude-plugin/plugin.json` | |
   |---|---|
   | `servo` 1.0.0-beta.8, 1.0.0, 2.0.0, with the program | taken |
   | the same without `bin/servo`, or with one that can't be run | passed over |
   | `servo` 0.14.1, also with a `bin/servo` | passed over |
   | `servo-v1` 1.0.0-beta.5 | passed over |

3. **If `$HOPPER_SERVO` names a command that isn't there, hopper stops** and names it, as today. It doesn't take the plugin in its place.
4. **If there is none at all, `run` stops and `status` says so,** before anything is claimed:
   ``the command servo is not found, so install the plugin servo, version 1 or later, put `servo` in your PATH, or name it in $HOPPER_SERVO``
5. `hopper status` starts no servo, as today.
6. **The pages say it:** the README and the skill `hopper` say that servo comes as a plugin or as a command in the `PATH`. Step 1 of the skill `setup` takes either, and says that the plugin `servo` of a version before 1, and
   `servo-v1`, are the old servo. `servo-v1` is turned off for the project. The other has the same name and marketplace as the new one, so the old marketplace has to be removed, which the user does.

The packages in `hosts/` have the same files, as always. `hopper/` keeps its limit of 1650 lines.

## Notes

- A `$HOPPER_SERVO` of spaces only names nothing, as before, so the `PATH` and the plugin are looked at.
- As for jig, the installed entries are picked by the name before the `@`, from any marketplace, and the `plugin.json` decides. A version has to be three numbers with dots, with or without `-…` or `+…`.
- Only the plugin's version is checked. A `servo` in the `PATH` is taken as it is, as before.
- `tests/test_setup.py::test_the_pretend_slice_has_a_spec_like_a_real_one` still fails behind the walls, as it may not write to `/tmp`.
- servo reviews this after the push. It wasn't tried with the real plugin `servo`, only with a stand-in.
