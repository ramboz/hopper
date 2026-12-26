---
status: accepted
---

# ADR-0010: Help texts are short

## Context

Tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and the program exposes three commands: add, list, and report. Argument parsing uses the standard library argparse module, so every command and option carries a help string that argparse prints when the user runs `tally --help` or `tally COMMAND --help`.

The first version was written by one contributor who gave each help string the length and punctuation of a full sentence. The help for add, for example, described the amount, the category, and the date in complete sentences that ended with full stops. In a narrow terminal, argparse wrapped these strings over several lines, and the top-level listing of commands became hard to scan. A reader had to look past explanatory text to find the command names and what each one was for.

Much of that detail also repeated what the usage line already shows. The usage line lists each option by name and metavar, and the expected format of each field is documented separately in the project README. A help text therefore needs only to say what a command is for, in a phrase that fits beside the command name without wrapping. Contributors adding new commands also copy the style of nearby commands, so an inconsistent sentence tends to spread through the file that defines the parser.

The decision below settles the form of every help text so that the listings stay compact and read the same across commands, whoever writes the next one.

## Decision

A help text is one phrase in lowercase without a full stop.

## Options rejected

We considered keeping full sentences and only shortening the worst cases. This was rejected because the problem is the convention, not individual strings. Any rule that allows a long sentence invites the next contributor to write another, and reviewers would have to judge length each time, which is the judgment the project wants to avoid. Length limits on sentences are also hard to check automatically, so the rule would rely on review alone.

We also considered giving each command a summary line plus a longer description, shown by a separate `tally help COMMAND` subcommand. This adds a second help mechanism that the parser must maintain alongside argparse, and it hides detail from the `--help` output that users already expect when they type the flag. Users would also have to learn a second command to find the longer text. The extra text would still need a format, so the problem would move rather than disappear.

Finally, we considered generating help text from function docstrings. Docstrings are written for maintainers and tend to be longer than a phrase, so the generated output would inherit that length and the same wrapping problem, with a build step added to keep the two in sync. Generated text would also replace the phrases already in use, forcing edits to every existing command.

## Consequences

Help output becomes short and uniform. Each command's entry in the top-level listing fits on one terminal line, and a reviewer can check a new help string against the decision by asking whether it is a single lowercase phrase. Review gets quicker because no one has to weigh wording against a length standard.

The cost is that some detail no longer appears in the terminal. Anything beyond the phrase has to live in the README or in other documentation, and a user who wants a full explanation must look there. Some contributors will find this terse; the project accepts that trade-off in exchange for listings that scan well.

Existing help strings must be rewritten to match. The change is confined to the parser definitions, so it alters how help is shown and nothing else about the program. Because every new command follows the same pattern, the listing should stay readable as the command set grows.

Tests or scripts that match help output word for word will break when the wording changes and need updating. That is a small, known cost given how little help text the tool contains.
