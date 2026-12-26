---
status: accepted
---

# ADR-0025: No vendored code

## Context

Tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a plain text file, and the program offers three commands: add, list, and report. The whole codebase is small enough that one maintainer can read it in a single sitting, and keeping it that way is one of the project's main goals.

While building the report command, a contributor found a neat function on a public snippet site that lays out a table of totals with aligned columns, and proposed pasting it straight into the module. The same contributor suggested copying an argument-splitting helper from a larger open-source project, since it handled more quoting edge cases than the approach we had sketched. Both snippets carried permissive-looking licenses, but nobody on the project had reviewed them, and neither came with more than a link in a comment showing where it came from.

The underlying question was whether code written by people outside the project should live inside the repository's source tree at all. Copied code drifts quickly once someone edits it locally, and the license terms attached to it are easy to forget when the file is later moved or reformatted. A fix published upstream never reaches the copy, so the project quietly inherits bugs it does not know about. Readers also cannot easily tell which lines the maintainers wrote and which came from somewhere else, which makes review and later debugging harder. Reviewers would have to check each imported block by hand against its origin, and that cost grows with every addition. Snippets, single files, and whole packages all raise the same concerns, so the team needed one answer that covered every case instead of a fresh judgment call each time someone found a useful function online.

## Decision

No third-party code is copied into the repository.

## Options rejected

Two alternatives were considered and set aside. The first was to vendor the argument-splitting library in full, placing a pinned copy under a `third_party/` directory and importing it from there. This would have preserved the upstream license file and made updates a matter of replacing the directory, but it would bring in far more code than tally uses, and the copy would still sit in our repository, carrying every upstream change or omission with it. Maintainers would then be reviewing thousands of lines they never wrote in every diff that touched the tree. Reviewers would also have to decide whether each later upstream change was relevant to us, a question that never arises when the code is not in the tree at all.

The second was to copy only the snippets we needed, each with its original license header and a comment naming the source and the date it was retrieved. This looks tidier and avoids pulling in unused code, but it leaves the same drift problem in place, only in smaller pieces. Each pasted function would still need separate tracking, and the attribution comments would be easy to lose during the next refactor. It would also set a precedent that small copies are acceptable, which invites the same discussion again for each new helper.

## Consequences

Because no third-party code is copied into the repository, the source tree contains only what the project's own authors wrote. Reviewers can read any file and know where its lines came from, and nobody has to track which pasted blocks have drifted from their origins. License questions become simpler for the same reason, since there are no embedded license headers to keep in sync with the code around them. The source tree also stays small, which keeps the single-sitting readability goal intact.

The cost is that some work takes longer. A helper that a contributor could have pasted in minutes now has to be written and tested by a maintainer. Upstream fixes to similar code will not flow into tally automatically, so the project has to watch for them itself when they matter. Reviewers gain a simple test to apply: a block that clearly came from elsewhere is a question to resolve before merge, not a detail to fix afterwards.
