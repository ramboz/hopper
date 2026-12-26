---
status: accepted
---

# ADR-0055: One writer at a time

## Context

tally keeps every expense in a single file, one JSON object per line. The three commands are small: add appends a line, list reads the file and prints matching lines, and report reads the file and totals amounts. The file is opened, appended to, and closed within each command. Nothing in the program keeps state between invocations, so the file is the only shared thing, and it is the only place where two processes can collide.

Most of the time the collision case is hypothetical. tally is used by one person from one shell, and a command runs for a few milliseconds before it exits. Still, nothing stops someone from starting two adds in two terminals, or from running a report from a cron job while an add happens by hand. When two writers append at the same moment, the bytes of their writes may interleave, and a line can come out partly from one writer and partly from the other.

The question is whether tally should guard against this. Guarding means choosing a mechanism, deciding where its lock lives, and handling the case where a process dies while holding it. Each of those adds code and failure modes to a program whose whole purpose is to stay small. The usage pattern is narrow, and the cost of a rare interleaved line is a line the user can see and fix by hand. We therefore weigh the cost of protection against the rarity of the problem and accept that tally will not guard against it.

## Decision

tally takes no lock on the log. Two commands that write at the same moment are not supported.

## Options rejected

The first option was an advisory lock. Each add would take an exclusive lock on the log file with fcntl.flock before writing and release it afterward. This works between tally processes on one machine and is only a few lines of code. It was rejected because the lock binds only processes that take it. Any other program or editor that touches the file ignores it, and on some network filesystems the lock is silently ignored. A reader that runs during a write sees the same gap, since the lock does nothing for readers. The protection is smaller than it looks.

The second option was a separate lock file, created with exclusive open before each write and deleted afterward. It needs no special system call, but it fails badly. If a process dies between creating and removing the file, every later add refuses to run until someone deletes the stale file by hand. That turns one rare collision into a repeated outage for a tool meant to be used without thought. Users would learn to distrust it, and the error message would not explain what to do. Retrying after a timeout hides the stale file, but it brings back the race the file was meant to prevent.

## Consequences

Two commands that write at the same moment are unsupported, and tally does nothing to detect that it happened. Users who run add from more than one terminal, or from a script that overlaps with a manual add, should expect that a line may come out damaged and that the damage may go unnoticed until someone reads the file. The file stays readable by hand, so repair is possible.

Code stays smaller. There is no lock file to clean up, no stale state to explain, and no system call that behaves differently across platforms. A user who sees a damaged line can fix it by hand, and nothing else in the program needs to change. The cost falls on the people using the tool, who must know the rule and avoid overlapping writes. Any future change that adds a second writer, such as a sync job or another frontend, reopens this question and needs its own decision.
