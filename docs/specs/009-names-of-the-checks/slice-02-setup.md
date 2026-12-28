---
status: ready
tests: acceptance/test_009_02.py
needs: 009-01
---

# 009-02: A new project gets the new names

The files are those of the skill `setup`: `SKILL.md`, `servo.yml` and `ruleset.json` in `skills/setup/`.

## Acceptance Criteria

1. **The workflow has the job `servo-tests-and-rules`** in place of `servo`, and still the job `unclaimed`. No job is called `servo-code-review` or `servo-review`: GitHub would take its green check for
   the review. All else in the workflow stays, such as its rights and its events.
2. **Both lines that call servo name the same release,** `v1.0.0-beta.7` or later. For `v1.0.0-beta.7` that is the commit `10452e8539542b078ca74b0e7f67ec53305d1465`. The first of the two has the version as a comment.
3. **The branch rules ask for `servo-tests-and-rules` and `servo-code-review`,** and for no other check. The first still counts only from GitHub Actions if it does so today. All else in the rules stays.
4. **`SKILL.md` names the two results by their new names** in step 4, where the first pull request fails and the trial passes, and in step 5, where it says what has to be green. In step 4 it says that
   `servo-code-review` starts with "not reviewed" when nothing is claimed.
5. **Step 1 asks for a servo and a hopper that know the new names:** it has the agent run `servo --version` and `hopper --version`, and stop with an older one. Needed are servo `v1.0.0-beta.7` and hopper
   `v0.2.0-beta.2`, or later. It says that servo `1.0.0-rc.1` is too old, as it came before the betas, though its name sounds newer. An older servo would set `servo-review`, for which the new rules don't ask,
   and an older hopper would wait for `servo` without end.
   A clone of hopper's `main` says `0.1.2`, as the releases are commits beside it, and is stopped too: the user takes a release.
6. **A project whose workflow on main has the job `servo` keeps the old names.** Step 4 says that its trial shows `servo` and `servo-review`. Step 5 says that its rules have to ask for these two, and has the agent put them
   into a copy of `ruleset.json`, as the new ones would never come. The skill doesn't ask the user to change the project.
7. **The skill `hopper` says that it waits for the check `servo-tests-and-rules`,** and that an older project has it as `servo`.

The packages in `hosts/` have the same files, as always.
Two tests in `tests/test_setup.py` expect the old names, and change with this slice.
