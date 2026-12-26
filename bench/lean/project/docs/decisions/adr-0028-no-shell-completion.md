---
status: accepted
---

# ADR-0028: No shell completion

## Context

tally is a small command-line expense log written in Python. It keeps its data in a single file with one JSON object per line, and it exposes three subcommands: `add` records an expense, `list` prints recorded entries, and `report` summarizes totals. It is used interactively from a terminal, usually by one person, and most sessions involve only a few invocations.

Early in the project, a contributor asked whether tally should install shell completion so that subcommand names and flags could be filled in with the Tab key. The request is reasonable, because completion is a common expectation for command-line tools and would make the three subcommands quicker to reach. The cost is not small, however. Completion scripts differ between bash, zsh, and fish, each has its own installation path, and each must be kept in step with the argument parser whenever a subcommand or flag changes. The argument names in tally are few and stable, and the help output already lists them clearly.

The project needed a settled position so that the question would not be reopened every time someone asked for it. The decision is that tally ships no completion scripts. This record explains that decision and the reasoning behind it.

## Decision

tally ships no completion scripts.

## Options rejected

Generating completion scripts for each shell from the argument parser was the first option considered. Libraries can produce these scripts automatically, which removes most of the hand-written work. The output still has to be installed separately for each shell, and users must regenerate it after upgrading tally, so the maintenance burden moves to the user rather than disappearing.

A second option was a dedicated completion package distributed alongside tally with its own release cycle. This would separate concerns, but it would add a second artifact to version, test, and document. For a tool with three commands, that overhead is out of proportion to the benefit.

A third option was a dynamic completion hook that calls tally itself each time the user presses Tab. This avoids maintaining static scripts, but it starts the Python interpreter on every completion request and depends on a completion protocol that differs across shells. Its behavior would be harder to predict and to debug than the cost of simply typing the full subcommand name.

## Consequences

tally will continue to ship without completion scripts. Users who want Tab completion will have to obtain it through their own shell tooling, and the project will not provide, test, or support those files. Typing `tally rep` instead of `tally report` costs a few keystrokes, which is a modest price for a tool this size.

Contributors gain the freedom to rename or restructure arguments without updating completion data in step with the change. The main risk is that new users may expect completion as a baseline. If the command set grows substantially, that expectation should be weighed again, and any change would need its own decision rather than an incremental addition to this one.
