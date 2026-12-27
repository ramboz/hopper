---
status: done
tests: acceptance/test_007_05.py
---

# 007-05: The guide for a new project closes two more ways around the tests

`skills/setup/SKILL.md` shows a `servo.json` whose `owner_files` keep a worker from the settings of the tests and the linter. Three things are missing there. Each can make a check pass that should fail:

- pytest leaves out a folder that has a file `pyvenv.cfg`.
- ruff leaves out what a file `.ignore` names, in any folder.
- ruff leaves out what a `.gitignore` names, in any folder. Workers change that file for good reasons, so it can't be the owner's. ruff's option `--no-respect-gitignore` is the way out. It covers `.ignore` too,
  which stays in the list for projects that call ruff without the option.

## Acceptance Criteria

1. In the example of `servo.json` in `skills/setup/SKILL.md`, `owner_files` also has `**/pyvenv.cfg` and `**/.ignore`, with all that it has today.
2. `lint` in the example is `.venv/bin/ruff check --no-respect-gitignore . --extend-exclude acceptance`.
3. The paragraph on `owner_files` below the example names `pyvenv.cfg`, `.ignore` and `--no-respect-gitignore`. It says what each of the two files does, why `.gitignore` isn't in the list, and what the option costs: ruff then also
   reads Python files that git ignores, such as generated ones. `.venv`, `venv`, `dist` and `node_modules` it leaves out anyway, and other folders can go into `extend-exclude` of ruff's settings, which are the owner's.
4. `hosts/claude` has the same text.

servo's own guide gets the same names and the same option (servo's slice 056-01). `prove.py` needs no change: it runs whatever `servo.json` has.

## Changes to tests

- `test_no_worker_may_change_how_the_tests_run_from_a_subfolder` in `tests/test_setup.py` lists the names that the example and this repo's own `servo.json` need. It gets `pyvenv.cfg` and `.ignore`.
  This repo's `servo.json` has them already. No other test of today has to change.

## Notes

- Nobody has reviewed this: no agent could be started. With `servo.json` here, `servo review` after the push is the review.
- Built in a sandbox that can't write to `/tmp`. So `tests/test_setup.py::test_the_pretend_slice_has_a_spec_like_a_real_one` failed, before the change too, and tests that need the walls were skipped. All other tests that were run passed.
- Run in one call with a file of `acceptance/`, 26 tests of `tests/test_setup.py` and `tests/test_host_packages.py` fail on that `/tmp` restriction, before the change too. Run apart, as AGENTS.md says, they don't.
