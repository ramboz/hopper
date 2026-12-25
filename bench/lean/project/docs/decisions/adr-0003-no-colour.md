---
status: accepted
---

# ADR-0003: No colour in output

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and three commands work on that file: `add` appends an entry, `list` prints the stored entries, and `report` prints totals. The tool runs in many places: local shells, remote sessions over SSH, continuous integration logs, terminals embedded in editors, and terminals that were configured by someone else years ago. It has no configuration file and no third-party dependencies, and the project aims to keep it that way.

Colour in terminal output causes recurring trouble in exactly these settings. Escape sequences that render correctly in one emulator appear as stray characters in another, and they corrupt any captured output that is later searched with grep, pasted into a ticket, or fed to another program. People who redirect output to a file receive control characters they did not ask for. Log collectors often display the raw codes verbatim. Each of these failures produces a support question or a debugging session, while the benefit of colour in a tool that prints a few lines of totals is slight.

Users want output they can predict and copy, and they expect the same text whether they run a command at a desk or inside a script. Any code path that changes the output depending on the environment, such as checking whether standard output is a terminal, adds a branch that must be tested and explained, and it makes the behaviour differ between an interactive shell and a scheduled job. The team therefore weighed whether colour was worth that cost, and the alternatives below were considered and set aside.

## Decision

tally prints plain text without colour or styling, on every terminal.

## Options rejected

The first option was to colour output only when standard output is a terminal. This is the most common convention, and it keeps piped output clean. It was rejected because the same command then produces different bytes depending on where it runs, and terminals that claim to be interactive but handle escape codes poorly still show garbage. The test suite would also need to exercise two output paths, and every bug report would start with the question of whether the user's terminal was detected correctly.

The second option was an opt-in `--color` flag, so that default output stays plain and users who want colour ask for it. It was rejected because the flag adds a parsing surface and a second output path for a feature with little demonstrated demand. A flag that few people use still needs documentation, tests, and ongoing maintenance, and it still leaves the captured-output problems for anyone who turns it on.

The third option was to use emphasis without colour, such as bold or underlined headers and totals. Bold and underline rely on the same escape-sequence mechanism as colour and suffer the same problems on terminals and in captured logs. They would reduce visual clutter only slightly, so they offer little relief from the costs that motivated this decision.

## Consequences

Output is plain text on every terminal, so a captured run, a pasted snippet, or a grep result matches what the user saw. Tests can compare output as exact strings without stripping escape sequences, and the code has one output path to maintain. Documentation needs no section on terminal support or on which terminals are known to work.

The cost is a less visually distinct `report` command. Totals and section headers are separated by blank lines and plain labels instead of colour, so a long report takes a little more effort to scan. Users who want highlighting can pipe the output through tools they already control, which keeps that choice with the user rather than the program.

Any future request for coloured output will need to address this decision directly. It cannot arrive as a small feature addition, because it changes the behaviour that scripts, tests, and support answers currently depend on.
