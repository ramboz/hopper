---
status: accepted
---

# ADR-0014: The log is append-only

## Context

tally records expenses in a plain file, one JSON object per line, and three commands work with it: add, list, and report. The file does not stay on one machine. People copy it between computers, sync it through shared folders, and compare copies to check whether two machines agree about what was spent. Those comparisons are why the file's history matters. When two copies disagree, the people reading them need to see which lines came first and whether anything was dropped, because the copies are the only record of what happened.

A line that has been edited in place, or that has vanished from one copy, looks exactly like corruption. Someone comparing two files cannot tell a deliberate change from a damaged disk, a bad sync, or a careless edit. The tool has no way to explain such a difference afterward, so the expense it describes becomes impossible to account for. Expense records are often reviewed weeks later by someone who was not there when the entry was made, so the log has to work as a history, not as a snapshot of the present.

Writing is also fragile. A tool that rewrites the whole file to change one line must hold all of its contents in memory, produce a replacement, and hope nothing interrupts it. If the process crashes or the disk fills partway through, the file can be left truncated, and every expense in it is at risk, not just the one being changed.

These pressures make the existing lines the thing to protect. This record addresses how tally should change what a user has already recorded, given that the file must stay trustworthy when it is copied, compared, and read later.

## Decision

tally only ever adds lines at the end of the log. It never changes, removes or reorders a line that is there. A correction is a new line that refers to the earlier expense by its id, and readers apply it.

## Options rejected

Rewriting the file in place was the first option considered. Tally would read every line, change the one that is wrong, and write the whole file back. This keeps the file looking clean, and a list would show only current values. It was rejected because it erases history: once the old line is overwritten, nobody can see what was recorded before or when it changed. Copies on other machines still hold the old version, so the next sync produces a conflict with no way to tell which version was intended. It is also fragile, since a crash partway through the write can lose the entire log, not only the line being changed.

Keeping corrections in a separate file was the second option. Edits would go into a second file, and reports would merge the two. This leaves the main log untouched, which addresses the history concern. It was rejected because the correction and the expense it modifies would then live in different files that may be synced, copied, or moved independently. A copy of the main log without the correction file would show the original amount as if it were still true, and a correction file without its log would refer to entries the reader cannot find. A correction only makes sense next to the entry it corrects, so it belongs in the same file.

## Consequences

Every change to a recorded expense becomes an addition, so the log only grows. Readers must apply corrections in the order they appear to reach the current picture, which means list and report resolve correction lines each time they run. Because the order is fixed by the file itself, two copies that contain the same lines will always produce the same result. Nothing is ever erased from view: a reader who wants the original value still finds it, and that is intended. Writing becomes simpler to make safe, since appending is the only operation the file needs. The cost is that correcting an entry takes two steps, entering the correction and accepting that the earlier line remains in the file. That cost buys the ability to explain any expense later.
