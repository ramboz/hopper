---
status: done
tests: acceptance/test_007_04.py
needs: 007-01
---

# 007-04: Add `hopper --version`

hopper can't say which version it is.

**The part about hopper 0.1 was taken out on 2026-12-27, the day it was merged, by the owner's word.** It answered the old commands (`next`, `claims`, `claim`, `release`, `run --once`) with what to do now, and said that 0.1
may have made a claim that this computer doesn't know. Nobody is known to need it. Don't build it again.

## Acceptance Criteria

1. `hopper --version` prints `hopper` and the version, such as `hopper 0.1.2`, in one line, and ends with 0. It works in any folder, also without git, and from each of the three packages in `hosts/`.
2. The version is `__version__` in `hopper/__init__.py`. It is the same as in every `plugin.json` and in `pyproject.toml`, and its line ends with `# x-release-please-version`, so that a release raises it with the others:
   `__version__ = "0.1.2"  # x-release-please-version`.
3. `hopper run`, `run --all`, `status`, `status --json` and `--help` work as before, and other wrong words give the general message as before.

## Changes to tests and pages

- No test of today has to change.
- README.md, under "Commands", gets `hopper --version`.

## Notes

- The first try was refused by the check `unit`, rightly. The acceptance test of criterion 1 runs the three packages in `hosts/`, which leaves `__pycache__` there, and `tests/test_release.py` then counted
  that bytecode as part of a package. The release zips and `build_host_packages.py --check` leave it out, so the test now does too. It was not a criterion that changed what the test checks: the test
  depended on whether a package had been run in the checkout.
