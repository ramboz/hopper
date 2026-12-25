---
status: ready
---

# 004-03: The check, the review and the second try

## Acceptance Criteria

1. hopper waits for the `servo` job of the commit that it pushed, not of an earlier one. When the job passes, it runs `servo review` and logs its cost.
2. If the check or the review fails, a second worker starts from the branch as it was pushed and gets the reasons: the lines that servo printed, or the
   reviewer's blockers. Its commits are added to the same pull request.
3. A try that failed before anything was pushed is followed by a second one from main, with the reasons.
4. After the second failed try there is no third. The pull request gets the label `stuck` and a comment with the reasons. If there is none, `hopper status`
   shows them.
5. When both checks are green, the slice is finished for hopper if `merge` is `owner`: the pull request is marked ready for review and stays open.
6. If `merge` is `auto`, hopper asks GitHub to merge exactly the commit that was checked, and then deletes the claim branch. It never uses an admin's way
   around the rules. If GitHub refuses, the pull request stays open with the reason in the log.
7. `merge` is read from main at that moment, so a pull request can't switch it on.
8. A job that hasn't ended after 30 minutes, or no job at all, is not a pass and not a failure: hopper leaves the pull request, says so, and the
   next `hopper run` goes on from there.
9. A review that ends without a verdict twice is not a failed try of the worker. The pull request waits, and the reason is shown.
