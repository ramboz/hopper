---
status: accepted
---

# ADR-0006: Releases are git tags

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and the program offers three commands: add records an expense, list prints the stored entries, and report totals them by month. The project has one maintainer today, but the author expects several people to run it on their own machines, and at least one of them keeps a copy of the data on a laptop that is updated only occasionally.

The open question is how to tell people which version of the program they are running. The source currently carries no version number. People who report problems describe what they did rather than which commit they had, and the maintainer has been reconstructing versions from file timestamps. That is tolerable for one person but breaks down as soon as someone asks whether a fix has reached them.

The project already lives in git, and git already gives every commit a stable name. What is missing is a convention that marks particular commits as the ones users should treat as releases. The project is small enough that a heavy process would cost more than it saves. Whatever mechanism is chosen should take the maintainer under a minute from the command line, should not depend on any hosting service, and should be visible to anyone who clones the repository without extra setup. Nobody outside the maintainer has asked for binaries, and the author would prefer not to build any.

Two further facts narrow the field. All work currently lands on the default branch, so there is no separate integration line to manage. And the program does not check for updates, so the mechanism has to work for people who pull code by hand rather than through an installer.

## Decision

A release is a git tag on the default branch, and nothing else.

## Options rejected

A version constant in the source, bumped by hand in the commit that prepares a release. Its main appeal is that it is readable from inside the program and needs no tooling at all. It was rejected because nothing ties the constant to a commit a person can check out. A commit can change the constant without being a release, and a release can be cut without touching it, so the two drift apart over time.

A release branch for each version, cut from the default branch and kept alive for fixes. This gives a place to apply patches to older versions. It was rejected because no user currently runs an old version and needs a patch. Each long-lived branch also doubles the places a fix must be applied and checked, and keeping several branches current would cost more attention than a project with one maintainer can spare.

Hosted release objects with uploaded packages, which would provide a download page and formatted notes. It was rejected because it ties the process to a single hosting service, adds an upload step the maintainer has to remember, and publishes built artifacts that duplicate what anyone can produce from a tagged commit. The author also finds the upload flow tedious enough that releases would be skipped in practice.

## Consequences

Anyone can see which code a release contains by running one git command, and the same command works in every clone. Because releases sit on the default branch, a fix merged after a release appears in the next tag with no extra bookkeeping. The cost is that a fix for an older release cannot be shipped separately; anyone who wants it has to move to the newest tag. A tag names a commit and nothing more, so a reader who wants to know what changed between two releases reads the commit log between them. Tags can also be moved or deleted, and moving one silently changes what a later fetch shows people, so published tags are effectively permanent for anyone who has already fetched them. The convention costs almost nothing to adopt, which suits a project this size, but it provides no download page and no place to attach a built package.
