---
status: done
---

# 006-02: A pull request that is behind main is brought up to date

The branch rules take only what is up to date with main. So each merge puts the other open pull requests "behind", and somebody has to press a button and ask for another review.

## Acceptance Criteria

1. When GitHub says that the pull request of a slice is behind main, hopper merges main into the slice's branch, pushes that without force, and goes on with the check and a new review for the new commit. This holds while it waits for the check, before a merge
   with `merge: auto`, and for pull requests that wait for the owner.
2. Of those that wait for the owner, each `hopper run` brings at most one up to date, the first in order of the slices, before it starts new work: each merge would put the others behind again, and each review costs money. If one that waits is up to date already, none is touched.
3. It is no try, and starts no worker. If the check or the review then fails, that is a failed try, and another worker starts if there are tries left.
4. hopper makes the merge in its own repository, without running anything of the project, git hooks and merge drivers included. If main and the branch conflict, nothing is pushed: the pull request stays as it is, and hopper says that it conflicts with main.
5. What came from main isn't taken for the worker's work afterwards: a later try starts with main's changes in its clone, and is refused only for what a worker changed. A worker's change of an owner file is still refused.
6. Left alone are: a branch that somebody else has pushed to, a pull request that is a stopped or stuck slice's, and one that passed without a review, as an owner's `servo: accept` holds for one commit only.
7. If hopper is killed at any point of this, the next run goes on, and nothing is merged twice or lost. A review that doesn't fit into the day's limit waits for the next day.
8. `hopper status` shows a waiting pull request that is behind main as such, and what will happen next.

## Notes

- **When hopper asks (1).** Before the check, before the review, before the merge, and while there is no job yet. While a job runs, it lets it end and asks then. It takes
  GitHub's word `behind`, and looks itself only whether main is in the branch already, as GitHub may be late to see a push.
- **GitHub's word has limits.** It has one word for a pull request, and `draft` or `blocked` may hide that it is behind. Then hopper notices only when it is marked ready:
  before the merge with `auto`, or at the next run if it waits for the owner. That costs a second review.
- **How the log says it (5, 7).** As a line `taken` with `base`, the commit of main that was merged in, and `head`, the merge. It is written before the push, and the steps after it
  are those of a try, so a killed run goes on as after one. From then on `base` counts as the main that the worker's work is compared with. There is no new kind of line, so gauge needs no change.
- **The merge (4)** is made by `git merge-tree` in an empty repository, `empty.git` beside `repo.git`, that uses the same objects and has no settings and no attributes. So `merge=union` in
  the project's `.gitattributes` doesn't count either, and such a file may conflict.
- **`hopper run` without `--all` (2)** ends after the pull request that it brought up to date, as after any other work that was left. The next run starts new work.
- **Of those that wait for the owner (2)**, one with a conflict is named and passed over. If one was brought up to date in an earlier run and still waits for its check or review,
  none is touched. If GitHub doesn't know the state of one of them after a minute, none is touched either.
- **`servo check --static` isn't asked before the push of a merge.** The worker's part was looked at when it was pushed, and the rest is main's. If a new rule on main refuses the two together, the job
  on GitHub says so. That is a failed try, and the next worker starts from the merge, with main's changes.
- **If the remote refuses the push**, that is no failed try, as no worker could do better. The slice waits. Title and text of the pull request stay as they are, also if the owner has changed them.
- **Files that main has moved (4, 5).** A fresh review showed that git takes a worker's change along when main moves the file, also into `.github/workflows/` or to an owner file. hopper pushed that
  unseen, and a workflow could have started. Now renames aren't followed, so it is a conflict, which the owner solves. That holds for harmless moves too.
- **What conflicts with main gets no review.** hopper asks GitHub before it pays, and waits. If GitHub still doesn't know after a minute, it pays all the same.
- **With `merge: owner`, a run brings each pull request up to date once** at most. If main moves again meanwhile, the owner gets it as it is, and the next run goes on. Before, a main that never rests could
  cost a review after each review, up to the day's limit. With `auto` there is no such limit, as the slice has to get in.
- **An owner's `servo: accept` for a commit whose review gave no verdict** is lost if main moves before the next run, as hopper hears of it only by asking for the review. The branch rules wouldn't have let that commit in either.
- **A conflict (4)** is said again by each run until the owner has solved it. A pull request that isn't finished waits until then, without a review.
