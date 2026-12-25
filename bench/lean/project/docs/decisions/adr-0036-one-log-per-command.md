---
status: accepted
---

# ADR-0036: One log per command

## Context

Tally is a small command-line expense log written in Python. It keeps its data in a plain file, and each command (add, list, report) reads or writes that file. The program has not yet settled which file a command should act on. The question has become more pressing as people keep separate logs for separate purposes, such as a household budget and a work trip.

Recently the team discussed merging logs. Combining two files raised questions about identifiers. If two logs each assign ids from the same starting values, what happens when their contents are joined? Could an id from one log point to a different expense in another? Should ids carry information about where they came from? These questions are real, but nobody needs answers yet, because no current workflow merges logs. Answering them now would mean designing merge behavior, id migration, and conflict handling before anyone has asked for those features.

The tool is meant for individuals and small groups who want something easy to read, copy, and back up. A design that makes a single log harder to reason about has to justify its cost against an actual need, and no such need has appeared.

The decision therefore scopes each command to one log, the file that the `TALLY_FILE` variable names. Ids are unique within that log and are never used again. This keeps command behavior easy to explain: a command sees one file, and an id refers to exactly one expense in it. If merging is ever needed, it can be designed later against real requirements.

## Decision

A command works on one log, the one `TALLY_FILE` names. Ids are unique within a log and never used again.

## Options rejected

The first option was several logs with prefixed ids. Commands would read every log in a directory, and each log would give its ids a short prefix taken from its name, so ids from different logs could never collide and a merged view would stay unambiguous. This avoids designing merge behavior, which is its main appeal. We rejected it because every id would then need its prefix to be read correctly, making ids longer to type and remember. It also moves complexity into every command instead of solving a problem anyone has. It would leave open what a prefix means once a log is renamed.

The second option was random ids. Each expense would receive a random identifier, which stays unique across any collection of logs without coordination. We rejected it because users type ids when they refer to an expense, and random strings are hard to type and compare by eye. Short random strings also raise the chance of collisions, while long ones make the typing problem worse. The cost would fall on the most common interaction with the tool.

## Consequences

Each command stays simple. It reads or writes one file, and a user can copy, back up, or move a log as a single file. Switching between logs means setting `TALLY_FILE`, which users have to remember to do. There is no cross-log reporting, so a total across several logs needs a separate step outside the tool.

Ids remain stable inside a log. Once an id has been assigned, it is not handed out again, so a reference to an expense cannot quietly come to mean a different one. The cost is that ids are not guaranteed to be contiguous, and anyone who expects a simple counter will need to be told.

Merging logs is deferred. When it is needed, a later decision will have to handle identifier conflicts directly, with concrete requirements in hand. Until then, the question stays open and the code stays small.
