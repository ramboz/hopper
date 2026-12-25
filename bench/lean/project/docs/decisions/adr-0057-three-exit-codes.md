---
status: accepted
---

# ADR-0057: Three exit codes

## Context

tally is a small command-line expense log. It stores one JSON object per line in a single file and offers three commands: add, list, and report. Most people run it by hand, but the finance team also calls it from a nightly shell script that runs tally report and decides what to do next. That script needs to know how a run ended without parsing human-readable text, because wording changes between releases and is written for people, not programs.

Until now every failure exited with the same status, so the wrapper could only tell that something had gone wrong. In practice there are two very different kinds of trouble. One is a mistake in how the command was invoked, such as an unknown subcommand or a flag that does not exist. The caller should correct the invocation and run again. The other is trouble during the work itself, such as the data file being unreadable or a stored line that cannot be processed. Here retrying the same command will not help, and someone should be told that the run is broken.

The team wanted a small, stable contract that a shell script can branch on. The outcome of each run should be readable from one value, and the script's logic should stay a simple case statement that does not depend on the wording of any message. Until a contract like that exists, every change to a message risks breaking the nightly job without anyone noticing. This record fixes that contract for the exit status of the program.

## Decision

0 is success, 1 is a failure while working, 2 is wrong options. No other code is used.

## Options rejected

Keep one failure code. Every failure exits with 1, and callers tell the cases apart by reading the printed message. This is the smallest change, but the nightly script would then match on wording that the team has already agreed should not be relied on, and a reworded sentence would quietly change what the job does. The printed text is also meant for people and may be reworded at any time.

Give each error category its own code. Separate numbers for bad arguments, unreadable files, and malformed stored lines would let callers branch with more precision. This was rejected because the nightly script only needs to choose between correcting its input and raising an alert. Each extra value would have to be documented, tested, and mapped in every caller, and that cost buys no decision the team actually makes.

Adopt the sysexits.h convention, where usage errors exit with 64 and input or output errors with 74. This matches many Unix tools, but it spreads the contract across a wider numeric range that every reader would have to learn. Its numbers are also harder to remember when reading a script. Nothing else in tally depends on that convention, so the team would take on the lookup burden without gaining any compatibility it needs.

## Consequences

Callers can branch on three values and need no knowledge of message text. The nightly script becomes a short case statement: 0 lets the job continue, 2 prints usage and stops so a person can correct the invocation, and 1 raises an alert. The tests and documentation for tally only need to cover these three outcomes, which keeps the surface small.

The cost is coarseness. Two internal problems that need different fixes can share a code, so a caller that wants more detail still has to read the printed message, and this record does not change that. A new failure path will map onto one of the two failure codes, which fits the intent of the decision but will sometimes feel restrictive to whoever writes it. The script also cannot separate a corrupt data file from one that is temporarily unreadable, since both map to 1, and the team accepts that trade-off, which is reasonable at this size.
