---
status: ready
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
