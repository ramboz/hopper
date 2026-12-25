---
status: accepted
---

# ADR-0008: Commit messages say why

## Context

Tally is a small command-line expense log written in Python. It keeps each entry on its own line in a plain text file and exposes three commands: `add` records a new expense, `list` prints the entries, and `report` summarizes spending by period. The project has one maintainer and a few occasional contributors, and it is used mostly for personal budgeting. Because the codebase is small, its git history has become the main place where design knowledge lives. When someone returns after months away, they usually run `git log` or `git blame` to learn why a line looks the way it does.

That history has become hard to use. Recent commits carry messages such as "update report", "fix", and "more changes to add". The diffs show what moved but not why. A change that switched `report` from grouping by day to grouping by month left no explanation behind, and the next contributor had to reconstruct the motivation from a chat thread that nobody could locate. Each of those changes made sense when it was made, but only the author remembers the reasoning. Reviewers face the same problem. Without a stated purpose, they can only check whether a patch works, not whether it matches what the author intended.

The team agrees that the diff already records the mechanics of a change, so the commit message should record the reasoning behind it. Anyone reading the history should be able to recover why a change was made without asking the person who made it, which is often impossible for a project like this one. This decision sets that expectation and explains why it was preferred over the alternatives below.

## Decision

The first line says what changed, and the body says why.

## Options rejected

Keeping messages as they are was the simplest option. Reviewers could still ask authors to explain a change in the pull request discussion, and the explanation would be visible to anyone who looked at that review. Sometimes a reviewer would simply remember the context, but that memory is not available to later readers. The trouble is that pull request threads are not attached to the code. They are hard to find from `git blame`, they disappear when a branch is squashed, and they reach only the people who had access to the review. A commit that says nothing still leaves the next reader guessing, so this option was rejected.

Moving rationale into a separate changelog or issue tracker was the second option. A dedicated file would keep the reasoning in one place, and a tracker would allow long discussion. However, both drift away from the commit they describe. A changelog entry can be written after the code is merged, and it is easy for it to fall out of step with the branch that actually shipped. Two sources of truth also invite readers to check the wrong one. The project already uses git as its record, so a second store adds maintenance without improving what a reader can learn.

## Consequences

Authors now have to write a body for changes that matter. This takes more time than a one-line message, and some changes will need a short paragraph that may feel redundant. The project accepts that cost. Reviewers can check a patch against the reason stated in its message, and a reader of `git log` can follow the project's direction without digging through old pull requests or interrupting the maintainer.

Reviewers will sometimes need to push back when a body is missing or merely repeats the diff. That is a judgment call and will not always be applied consistently. The maintainer will watch whether the history improves over the coming months. If the reasons still fail to appear, the team will revisit the approach. For now, the expectation is that anyone reading the history can understand why a change happened without tracking down its author.
