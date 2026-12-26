---
status: accepted
---

# ADR-0013: No command aliases

## Context

tally is a small command-line expense log written in Python. It stores one JSON object per line in a plain file, and it offers three commands: add records a new expense, list prints stored entries, and report summarizes totals. The tool is used interactively and in shell scripts, so its command vocabulary is part of the interface that people type from memory and copy into automation.

During early use, the team noticed that the commands were long to type in daily use, and a proposal came up to give each command a shorter companion name, such as a single letter or a two-letter abbreviation. Discussion focused on convenience. Experienced users wanted to type less, and new users wanted a quick way to discover the tool. Nobody argued that the current names were wrong; the question was whether a second spelling for the same action would make the interface easier to use or harder to maintain.

The question matters because every name is a promise to users and to any script that calls the tool. Documentation, help output, error messages, and shell history all refer to command names. When one action has two names, each of those places has to choose one, or readers end up learning both forms. Tests must cover both spellings, and any future change to a command's behavior must be checked against each name. The tool is small, and its surface area is the main thing a maintainer has to keep stable. Shell users in particular tend to paste commands from notes and tutorials, so a name that works in one place but not another causes confusion.

## Decision

Each command has exactly one name.

## Options rejected

The first option was to keep the full names and add a second, short name for each command, so that `ls` and `list` would both work, along with `rep` for `report`. This is a familiar pattern in Unix tools, and it would have satisfied the people who asked for it. It was rejected because it doubles the names that every other part of the project must describe. The help text would need to list both forms, the test suite would need to exercise both, and any new command would raise the question of whether it also needed a short form. Short names could also collide with future commands or with what users expect `ls` to mean in a shell.

The second option was prefix matching, where any unambiguous leading part of a command name resolves to that command, so `tally rep` would run report. This avoids a separate table of names, but it makes the accepted vocabulary depend on which other commands exist. Adding a command later could make a prefix that used to work ambiguous, which would silently change what an existing script does.

The third option was a table of deprecated aliases mapping retired names to current ones. It would help if the tool had outside users to protect, but it has none yet, so it would carry code and documentation for names nobody has used.

## Consequences

Each command is reached by a single name, which means documentation, help output, examples, and tests each refer to one spelling. A user who learns `report` from the help text will find it in every script and tutorial that comes later. Maintainers have one name to keep stable when behavior changes, and new commands need only one name chosen and reviewed. The cost is typing. Daily use will be a few characters longer than it would be with aliases. Shell users who want shorter typing can still get it by defining their own functions or shell aliases in their own profiles, which keeps the choice with each person rather than with the project. That is an acceptable trade for a tool this small, and it keeps the command surface easy to explain. Reviews also get simpler, since a reviewer checking a change to `report` only has to confirm one spelling appears throughout the code.
