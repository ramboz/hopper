---
status: done
tests: acceptance/test_005_02.py
needs: 005-01
---

# 005-02: The branch of a merged slice goes

hopper deletes the branch `hopper/<slice>` after a merge that it asked for itself. When a person merges, or hopper is killed between the merge and that, the branch stays.

## Acceptance Criteria

1. `hopper run`, with or without `--all`, deletes the branch `hopper/<slice>` of a slice that was merged, and names the branch in its output. It does so also if no slice can be started. Main, the slice
   and what `hopper status --json` has on it stay as they were, and nothing is built or reviewed again. The next run says nothing about it.
2. The same if hopper was killed right after GitHub had merged, before it could delete the branch or write the line `merged` in its log. After criterion 1 as well as here, the log has exactly
   one line `merged` for this claim, as without the branch nothing else says it if the slice is changed on main later.
3. It deletes the branch only if all of these are true. Else the branch stays as it is:
   - the log on this computer knows the claim: a branch of another computer stays;
   - the slice is `done` on main;
   - GitHub says that the slice's pull request was merged: with one that is open, or was closed without a merge, the branch stays, also if the slice is `done` on main;
   - the branch is at a commit of hopper's own: where it was claimed, or one that hopper took over from a worker for this claim. If somebody has pushed to it, it stays, also if they do it in the
     very moment that hopper deletes it;
   - no other hopper on this computer is working on the slice, as in criterion 4 of slice 004-04.
4. If GitHub gives no answer about one pull request, or refuses to delete a branch, the run goes on to what it would do otherwise, with the same exit code. The next run tries again.
5. `hopper status`, with or without `--json`, never deletes anything.
6. `hopper/` still has at most 950 lines of Python without empty ones. Code may be shortened for that, as the spec says under "Room". No test is weakened.

## Notes

- `Hopper.sweep` does it at the start of each `hopper run`. It writes the line `merged` before it deletes, so a kill in between leaves the line.
- One narrow case keeps its branch: hopper is killed after GitHub has opened the pull request and before the log has its number, and a person merges before any later `hopper run`. The log then
  names no pull request to ask about.
- For room, a few statements in `walls.py` and `project.py` were joined onto fewer lines, and the sort key in `programs` is now a lambda. No behaviour changed.
