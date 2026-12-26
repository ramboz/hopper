---
status: accepted
---

# ADR-0017: No index or cache

## Context

tally is a small command-line expense log written in Python. Each expense is appended to one file, stored as a single JSON object on its own line, and three commands work against that file: `add` appends a line, `list` reads the file and prints what it holds, and `report` reads the file and totals spending. The tool serves one person on one machine, and the file is small enough that reading it in full takes well under a second.

During early design, the question was whether the program should keep anything beside the log to make reads faster. The obvious candidates were a sidecar index that mapped dates to byte offsets, so `list` could seek instead of scanning, and a cache of monthly totals, so `report` could answer without summing. Both are reasonable techniques in larger systems, and both would have been straightforward to build. The difficulty is that any derived file has to stay consistent with the log, and every command that writes must update it. A crash between the two writes, a hand edit to the log, or a copy of the log made without its companion file would each leave the derived data quietly wrong, and the error would show up only in a later report.

The log is the only source of truth the user cares about, so the design keeps it as the sole persisted file. Performance targets are set against the real scale of use, not a hypothetical one, and at that scale the simpler design costs nothing a user would notice. Keeping one file also means that backing up, moving, or inspecting the tool's data is a single operation, and that the program's behavior can be explained by reading one format.

## Decision

tally keeps no file besides the log.

## Options rejected

**Sidecar index.** A second file mapping dates to byte offsets in the log would let `list` seek directly to the relevant range. It was rejected because it duplicates the log's contents in a form that must be rebuilt or patched on every write, and because a stale index can cause `list` to skip or repeat lines without any error being raised. The seek savings are also small at the scale of use described above.

**Cached totals.** Storing monthly sums in a file would let `report` return immediately. This was rejected for the same consistency reasons, and more sharply: totals are the figure a user is most likely to trust without checking, so a cache that drifts from the log would produce the most damaging kind of error.

**Embedded database.** A SQLite file could provide indexing and aggregation through a query engine, without hand-maintained derived data. It was rejected because it replaces the plain log with an opaque binary store that the user cannot read or edit with ordinary tools, and because it adds a dependency and a second store whose contents must be reconciled with the text file the design is built around.

## Consequences

Because the log is the only file the program keeps, its state is exactly what the user sees when they open it. Backups, copies, and moves involve one file, and anyone can inspect or correct the data with an ordinary text editor. Testing is equally direct, since every check reads the same file the program writes. Writes stay simple too: `add` appends a line, and nothing else has to change in step with it. Maintainers also find the code shorter, since there is no code path for building, invalidating, or repairing derived data. A bug in read logic can be reproduced by running the same commands against a copy of the file, with no hidden state to reconstruct.

The cost is paid on reads. `list` and `report` scan the whole log, so their time grows with its length. At the scale this tool is used, that growth is invisible, but it is real, and this decision does not hide it. The trade is accepted here, and larger scales are handled by adding derived state only if this decision is explicitly revisited.
