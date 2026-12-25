---
status: accepted
---

# ADR-0048: The command line is built in one function

## Context

tally is a small command-line expense log written in Python. It stores every entry in a single file, with one JSON object per line, and it offers three commands: add, list, and report. The project has one maintainer and is expected to stay under a few hundred lines of code, so the design favors plain standard-library tools over frameworks.

In the first few weeks of development, argument handling grew faster than anyone planned. The add command gained options for category, date, and a free-text note. The list command picked up filters, and report needed its own grouping flags. Each command was written as its own small piece of code, with its own idea of which flags existed and what they meant. Shared concepts such as the date format were spelled out in several places, and a few of those copies disagreed.

This arrangement made the program hard to read. To learn what it accepted, a reader had to open several modules and reconstruct the answer by hand. Help text drifted away from real behavior, and a flag that worked for one command was named slightly differently in another. Tests that exercised parsing had to build each command's setup separately, so small changes broke unrelated tests.

The maintainer wanted one place where the full command surface could be seen at once. The standard library's argparse module already supports subcommands, shared option groups, and generated help, so no dependency is needed to get there. What was missing was an agreed location for parser construction. Without one, each new command would raise the same question again, and the answer would likely differ each time.

## Decision

`build_parser` in `cli.py` builds the whole parser with argparse. Commands register nothing elsewhere.

## Options rejected

Each command module could register its own subparser through a decorator that adds it to a shared registry when the module is imported. This keeps every command's flags next to its handler, which looks attractive. It was rejected because the parser's shape would then depend on import order and on which modules happened to load, and two commands could claim the same flag without an error being raised at a clear point. Discovery through imports also makes the complete parser hard to test, since a test must import the right modules first.

Adopting a third-party framework such as click or typer would bring decorator-based commands and generated help with less code. It was rejected because the project is small and deliberately limited to the standard library. A framework would introduce its own conventions for arguments and a dependency that must be installed wherever the tool runs. The argparse features the program needs are already available without it.

Each command could keep its parser in its own module, with a small helper module supplying the flags that several commands share, such as the date option. This removes duplicated definitions for common flags. It was rejected because the full command surface would still be spread across files, so a reader would still assemble it by hand, and the helper module would become a second place where flag behavior is decided.

## Consequences

Anyone reading the command line can now find its full shape in one function, and the generated help follows directly from the same definitions, so the two cannot drift apart. Tests can construct the complete parser once and check how it treats a given argument list, without assembling each command separately. Contributors adding a command or flag will all edit the same function, which makes overlapping changes visible during review rather than hidden in separate modules. A reviewer can see the whole effect of a change to the command line by reading one diff.

The cost is that `cli.py` will grow with every command, and the function will become long enough that a reader has to scroll to find a particular flag. The project accepts that trade for now, since the number of commands is small and the gain in readability is immediate. If the function outgrows a single screen, the question of how to organize it can be reopened, and that discussion should start from the actual size of the file at that time.
