---
status: accepted
---

# ADR-0005: The whole log is read each time

## Context

tally is a small command-line tool for keeping a personal expense log. Each expense is stored as one JSON object per line in a single plain text file, and the program supports three commands: add appends a new entry, list prints entries, and report summarizes spending by category and month. The file is expected to stay small, since it holds one person's routine purchases and grows slowly. Each invocation runs as a fresh process, so there is no resident state between commands; whatever a command needs must be obtained when it starts.

Several choices in the codebase follow from this shape. Because the file is plain text, users can open it in an editor, back it up with ordinary tools, or sync it through a folder service without any special handling. The project has no dependencies beyond the standard library, and the team wants that to remain true. Performance has not been a complaint so far. Commands are expected to finish well within a second on a typical laptop, and the report command already needs every entry before it can total anything, so it is natural to ask why the other commands should behave differently.

The question this record answers is how each command should obtain the entries it works on. The simplest answer is to read the entire file into memory at the start of every command and then work on that in-memory list. That is the approach taken here, and the rest of this record explains why it was preferred to the alternatives.

## Decision

Every command reads the whole log into memory.

## Options rejected

**Store entries in SQLite.** A database would let list and report ask only for the rows they need, and it would make filtering cheap as the log grows. It was rejected because the file would no longer be readable in an editor or safe to sync with ordinary tools, and it would add a dependency beyond the standard library for a workload that does not yet need one.

**Stream the file line by line.** Each command would read one line at a time and keep memory flat regardless of file size. It was rejected because report cannot produce any total until it has seen every entry, and list with any filtering would scan the whole file anyway, so the saving applies only to the simplest path and adds branching in the code for little benefit.

**Keep a cached index beside the log.** Lookups would go through a small index that is rebuilt whenever the log changes. It was rejected because it introduces a second file that can fall out of step with the log, and every add would have to update both in the right order, which is a failure mode the project would then have to think about in every command.

## Consequences

Reading the whole file keeps every command built on the same simple step, which makes the code short and easy to check. Each command sees one consistent snapshot of the log for its duration, so report and list cannot disagree with each other about what the file contains. The cost is that every invocation pays for the full read, and that cost grows with the file. Memory use grows the same way, though for a personal log this is unlikely to matter in practice. If the log ever becomes large enough that commands feel slow, the choice of reading everything will need to be revisited, and the read function is the natural place to start, because the rest of the code only sees the in-memory list. Keeping the read in one function also means a future change to a different strategy would touch only that function and not the commands that use the entries. Until then, the design favors simplicity over speed.
