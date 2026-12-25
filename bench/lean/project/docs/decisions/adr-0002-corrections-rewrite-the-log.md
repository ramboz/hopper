---
status: superseded
superseded_by: ADR-0014
---

# ADR-0002: Corrections rewrite the log

## Context

tally keeps its expense log in a single file with one JSON object per line. Three commands work on it: add appends an expense, list prints the expenses, and report totals them. Until now the log has been treated as an append-only history. When an expense was entered wrongly, the user did not change its line. Instead, a correction was appended as a new line that cancelled or replaced the earlier one, and list and report had to work out which lines still counted.

That early choice was reasonable when the tool was first sketched. Appending is simple, cannot damage existing data, and keeps a full trail of what was typed. In practice it made every reader carry the same interpretation logic. Each command had to replay the file in order, track which lines had been superseded, and agree on how a correction matched the line it corrected. Bugs in that replay logic showed up as totals that did not match what the user believed they had entered. The file was also hard to read by hand, because the current state was never written down anywhere.

The design has since been reviewed, and the append-only model is wrong for this tool. The log is a personal record of current spending, not an audit system, and the user cares about what the log says now. Replaying history to answer that question adds complexity without giving the user anything they asked for. The replacement decision moves the interpretation to the write path. When an expense is corrected or removed, the tool opens the log, changes or drops that expense's line, and writes the file again. Readers then see the current state directly.

## Decision

A correction or removal opens the log, changes or drops the expense's line and writes the file again, so the log always shows the current state.

## Options rejected

Keeping the append-only log and interpreting corrections on read was the earlier choice, and it is rejected for the reasons given in the context. Every command that reads the file would need the same replay and matching logic, and any mistake in that logic would surface as a wrong total with no obvious cause. Because the current state is never written down, a person reading the file by hand would also have to work it out line by line.

A separate corrections file, read alongside the log, was considered. It would leave the log itself untouched, but the two files would have to agree at all times, and a failure between the two writes would leave them out of step. Readers would still have to merge them before showing anything, so the complexity would move rather than go away. The tool would also have two places to check whenever a total looked wrong.

Moving the log into a database such as SQLite was considered. Updates and deletions would become simple statements, and the store would handle concurrent access. But it adds a dependency, replaces the one-object-per-line file that the tool is built around, and changes how the user inspects their data. That is a much larger change than the problem needs.

## Consequences

The log now always shows the current state. list and report read the file in order and sum what they find, with no replay and no matching of corrections to the lines they correct. Those commands are simpler and easier to check by eye.

The cost is that each correction or removal rewrites the whole file. For a personal expense log this is small and cheap, so the cost is acceptable here, but it grows with the size of the file. The old values are no longer kept in the file, so anyone who wants a history of changes has to keep it somewhere else.

All change logic now sits on the write path. Opening, changing and writing the file is the one place where something can go wrong while the data is in flux, so a partial write is the main risk to watch. Changes to that path deserve particular care, because a fault there affects the whole log rather than a single line.
