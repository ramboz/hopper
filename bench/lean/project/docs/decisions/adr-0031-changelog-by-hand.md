---
status: accepted
---

# ADR-0031: The changelog is written by hand

## Context

tally is a small command-line expense log written in Python. It keeps every entry in a single file, one JSON object per line, and offers three commands: add records a new expense, list prints stored entries, and report summarizes spending over a chosen period. Most of its users run it on their own machines to track personal spending. The project is maintained by a small team, and releases are cut when a set of changes is ready rather than on a schedule. The people who install releases rarely read the source.

Those readers care about how the tool behaves after an upgrade. They want to know that report accepts a new period, that a date is now read differently, or that a command writes to another location. They do not need to know which refactor landed, which module moved, or which test was added. The project currently has no changelog, so users learn about changes by reading the commit history, searching the issue tracker, or noticing that something is different after they upgrade.

Commit messages are written for contributors. They describe the code change in shorthand, and several commits in a typical week fix earlier commits made the same day. Anyone who wanted release notes from them would first have to decide which entries matter to a user, merge the churn, and rewrite the wording anyway. Generating the changelog from commits would carry the gap between what a commit says and what a user needs to know straight into the published notes.

The maintainers therefore need a place where each release is described by its effect on the people who use it. The work is small, but it needs one author who understands both the code and the user, and who reads the release from the outside before publishing it.

## Decision

Each release has an entry written for people, not generated from commits.

## Options rejected

**Generating the changelog from commit messages.** Requiring prefixes on commit messages and generating notes from them would make the output consistent and cheap to produce. The cost is that the prefixes describe what changed in the code, not what a user will notice. A commit labelled as a refactor can still change output formatting, and a fix commit may repair a bug that never shipped. The notes would be accurate about the diff and misleading about the product, and readers would have no reason to trust them.

**Generating the changelog from pull request titles.** Pull request titles are closer to user-facing language, and a tool could collect them automatically for each release. Titles are still written while the work is in progress, often before the behaviour is settled, and they are rarely revised after review. Some changes span several pull requests, and some pull requests change nothing a user would see. The result would be a list of work items rather than a description of what the release does.

**Publishing no changelog.** The simplest option is to leave the history alone and point people at the commit log. This costs nothing and creates no obligation to write anything. It also leaves each user to reconstruct what changed between versions, which is exactly the work a changelog exists to remove. The option is cheap for the maintainers and expensive for everyone else.

## Consequences

Each release will carry a short summary written in plain language, readable without knowledge of the codebase. The maintainer writing it has to read the release as a user would. That sometimes exposes a change that was judged minor during review but matters in practice, and it may prompt a fix or a note about a behaviour change before the release goes out. This takes time at release, and a release can wait while the wording is settled, so the project will ship less often than the code changes.

The notes can drift from the code, because nothing checks them automatically. A change that alters behaviour can be left out by accident. Reviewers will therefore need to look at the changelog as part of approving any change a user could notice, and contributors should expect to describe such a change in plain words as part of the same review.

The format will also depend on judgement rather than a template. Two maintainers may group the same changes differently, and that is acceptable. What matters is that a reader can tell, after upgrading, what to check and what has changed in the tool's behaviour.
