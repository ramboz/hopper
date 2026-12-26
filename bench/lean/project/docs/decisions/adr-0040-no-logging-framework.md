---
status: accepted
---

# ADR-0040: No logging framework

## Context

tally is a small command-line expense log written in Python. It keeps every entry in a single file, one JSON object per line, and exposes three commands: `add` appends an entry, `list` prints the stored entries, and `report` summarizes spending over a chosen period. A person runs it from a terminal, usually for a few seconds at a time, and the program has no background process, no network access, and no server component. Its users want a plain record they can read, back up, and edit with ordinary tools, so the data file is the real product and the program exists only to read and change it.

Because the program is so small, the question of how much visibility it should give into its own behaviour came up early. Python provides the standard `logging` module, which can emit levelled messages to files, streams, or external collectors, and developers often add it at the start of a project so that problems can be investigated later. Adopting it would mean deciding on log levels, destinations, rotation, and which events to record for each command. Each of those choices would then need to be kept consistent as the code grows, and each would add surface that has to be tested.

The central observation is that the expense file already captures what matters. Each line records a deliberate action the user took, and that history is what anyone would want to review. Diagnosing an unexpected result usually means running the same command again against the same file, which a tool this small makes cheap. A separate record of activity would duplicate information already present, would become a second artifact that could drift out of step with the first, and would add work to every invocation even when nothing has gone wrong. The costs outweigh the benefit for a tool of this scope.

## Decision

tally writes no log of its own activity and uses no logging library.

## Options rejected

*Standard logging to a file.* The most obvious choice is to route diagnostic messages through `logging` into a file beside the data. This brings familiar levels and formatting, but it adds a dependency whose handlers, formatting, and file lifecycle the program must manage. The file would grow with every use and would record nothing the expense data does not already hold, so it would carry maintenance cost without serving a purpose the user has asked for.

*A verbose flag that traces steps to stderr.* Printing internal steps when the user asks for more detail keeps output off disk and looks inexpensive to add. In practice every code path would carry trace calls that have to stay accurate as the code changes. The flag would also widen the command-line interface, which then needs documentation and tests. The traces would mostly help a developer who already has the source open, so the feature would be maintained carefully while rarely being used.

*An append-only audit file of invocations.* Writing one line per run to a separate file would give a complete history of what was executed. It largely duplicates the expense file, since each addition is already recorded there, and any change to the entry format would mean updating two copies. It would also need rules about location and retention that tally has no reason to define.

## Consequences

Readers of the code will find no logging calls, which keeps each module short and lets the data-handling logic be read directly. Nothing is written to disk beyond the expense file, so the only file a user needs to back up or inspect is the one they already know about. The cost falls on anyone who wants to investigate a surprising result after the fact: they must reproduce the command, and they cannot consult a history of past invocations. This is acceptable for a tool used by one person on one file, but it would become a real limitation if tally grew a background mode or ran unattended. Future contributors who want diagnostic output will need to add it deliberately, and this decision does not settle how that would be done. Dependencies stay limited to the standard library, which simplifies installation on any system with a Python interpreter.
