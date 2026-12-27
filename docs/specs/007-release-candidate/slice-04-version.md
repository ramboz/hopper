---
status: done
tests: acceptance/test_007_04.py
needs: 007-01
---

# 007-04: Add `hopper --version`, and plain words for the commands of 0.1

hopper 0.1 had other commands. A schedule that still uses them now gets a general message about wrong arguments at each start.

## Acceptance Criteria

1. `hopper --version` prints `hopper` and the version, such as `hopper 0.1.2`, in one line, and ends with 0. It works in any folder, also without git, and from each of the three packages in `hosts/`.
2. The version is `__version__` in `hopper/__init__.py`. It is the same as in every `plugin.json` and in `pyproject.toml`, and its line ends with `# x-release-please-version`, so that a release raises it with the others:
   `__version__ = "0.1.2"  # x-release-please-version`.
3. The commands of 0.1 end with exit code 2 and one line that names the old command and what to do now. It has no `usage:`, comes also in a folder without git, and nothing is claimed or changed:

   | Command | The line has |
   |---|---|
   | `hopper next`, `hopper claims` | `hopper status` |
   | `hopper claim 001-02` | `hopper run` |
   | `hopper release 001-02` | `hopper/<slice>`, as the branch to delete |
   | `hopper run --once`, alone or with other options, such as `--host claude --budget-usd 5` | `hopper run`, and `hopper.json`, as the place for the limits |

   What stands after `next`, `claims`, `claim` and `release` doesn't matter.
4. For a claim that this computer's log doesn't know, `status` and `run` still say `claimed by another computer`, and then the reason `hopper 0.1 may also have claimed it`. With `--json`, `state` stays as it is, and
   `reason` has those words. The advice after `next:` stays. A claim that is `changed by somebody` doesn't get that reason: this computer's log knows it.
5. `hopper run`, `run --all`, `status`, `status --json` and `--help` work as before, and other wrong words give the general message as before.

## Changes to tests and pages

- `test_the_status` in `tests/test_all.py` has a claim of another computer. Its line gets the reason. No other test of today has to change.
- README.md, under "Commands", gets `hopper --version`.

## Notes

- The first try was refused by the check `unit`, rightly. The acceptance test of criterion 1 runs the three packages in `hosts/`, which leaves `__pycache__` there, and `tests/test_release.py` then counted
  that bytecode as part of a package. The release zips and `build_host_packages.py --check` leave it out, so the test now does too. It was not a criterion that changed what the test checks: the test
  depended on whether a package had been run in the checkout.
