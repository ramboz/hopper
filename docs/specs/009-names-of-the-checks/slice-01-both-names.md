---
status: done
tests: acceptance/test_009_01.py
---

# 009-01: Both names of servo's check count

## Acceptance Criteria

1. **A check `servo-tests-and-rules` counts as `servo` does:** when it has passed, the slice goes on to the review and then waits for the owner, or is merged with `merge: auto`.
2. **When it failed, hopper reads what servo refused from the log of that job,** and the next try gets it.
3. **If a commit has both, the newer one counts,** by GitHub's number of the run.
4. **Only a run of GitHub Actions counts,** under the new name as under the old.
5. A project with the old name sees no change.
6. **hopper's messages name the job as GitHub does,** such as ``the job `servo-tests-and-rules` hasn't ended``. If there is none, they say `servo`, as before.

## Notes

- hopper now asks GitHub for all checks of the commit, 100 at a time, and takes servo's from them. With one question for each name, it would ask twice as often.
