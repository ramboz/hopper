---
status: done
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

## Notes

- **The day's limit and the review.** `servo review` asks a second time by itself when it gets no verdict, so twice its `max_usd` is kept free. If that doesn't
  fit in the day, the pull request waits for the next day. This second time is also what "twice" means in criterion 9: after one call without a verdict, hopper goes on
  to other slices, and the next run asks again.
- **Reasons (2)** are the lines `FAILED` and `NOT KNOWN` of the job's log, with their details, at most 40. If they can't be read, the second worker is told that.
- **What GitHub refuses to take** (a push rule, its own search for secrets) is a failed try too. The second worker starts from what is on GitHub.
- **A pass without a review** (servo's `round` is 0: main has no `review`, nothing is claimed, or an owner accepted it) is never merged by hopper. It is left to the
  owner, with servo's reason.
- **Merging (6).** hopper merges by squash, and first asks GitHub whether it would let anybody merge, as GitHub also lets some admins merge what the rules forbid. It
  tries for about a minute, since GitHub needs a moment to see a status. A refused merge is tried again by the next run.
- **The check can be started again** after it passed, by hand or because somebody edited the title. hopper asks for it before the review and right before the merge. If it is
  running, hopper waits as in 8. If it has failed, that is a failed try. GitHub's own `unstable` isn't enough, as `servo` may not be a required check.
- **The squashed commit** has the pull request's title and one line by hopper, so nothing from a worker's commit messages gets to main, where it could close an issue.
- **No job for a commit (8):** if GitHub says that the pull request conflicts with main or is behind it, hopper says so within a minute and goes on to the next slice. After a slice has waited
  once, each later run asks once. Since [006-02](../006-fewer-stops/slice-02-behind.md) hopper brings one that is behind up to date.
- **A job that ended in any way but success or failure (8)**, such as `cancelled` or `timed_out`, is no verdict and no failed try. Waiting is of no use, as GitHub doesn't start
  it again by itself. hopper stops waiting at once and says how it ended and what to do: start it again on GitHub, then `hopper run`, which waits for it as in 8.
- **No clear answer from `servo check --static`** isn't the worker's fault. The work is kept, the slice waits, and the next run asks servo again.
- **After the second failed try (4)** there are two more since [006-01](../006-fewer-stops/slice-01-escalate.md), if `hopper.json` has `escalate`.
- **Reasons are cut** at 6000 characters, for the second prompt and the comment.
- **A pull request that somebody closed** ends its slice as `closed`, without a second worker, and gets no second one.
- **No path of this computer** is in the comment, and nobody is called by an at sign.
- A branch that someone else has pushed to is left alone.
- **60 minutes instead of 30 (8)**, since 2027-01-01: in a larger project the job took 35 minutes, so hopper gave up each time and had to be started again.
- **If GitHub can't be reached**, hopper takes the step again, 5 times in all, since the same day: a single call without an answer had ended a run just before the merge.
