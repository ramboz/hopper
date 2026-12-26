---
status: accepted
---

# ADR-0056: Results and errors go to separate streams

## Context

tally is a small command-line expense log. Each expense is stored as one JSON object per line in a plain text file, and the program offers add, list, and report. The tool is meant to be used interactively and inside shell pipelines, for example when someone wants to feed the output of list into grep, sort, or a spreadsheet import.

Early versions printed everything to standard output, including messages about the data file in use, warnings about lines that could not be parsed, and confirmations after an add. That worked for a person reading a terminal, but it broke down as soon as output was redirected. A command like `tally list > march.txt` captured warnings alongside expense lines, and a report piped into another tool received text that was not data. Users had to filter output themselves, and those filters were fragile because the messages had no consistent format.

The team also noticed that messages served different purposes. A confirmation that an expense was added is status, which a person may want to see but a script does not need. A message explaining that the file could not be read is a diagnostic, which should stay visible even when a command's output is captured. Without a rule separating these, every new message required a fresh decision about where it belonged, and those decisions were inconsistent.

Unix programs have long used two output streams for this purpose. Results go to standard output, errors to standard error. This lets tally be used in pipelines without special flags, and it matches what users of other command-line tools already expect.

## Decision

Results go to standard output, errors to standard error.

## Options rejected

**Keep everything on standard output.** This required no change, and it was the existing behavior. Scripts would have to separate messages from data by pattern matching, which breaks whenever the wording of a message changes. A diagnostic printed in the middle of a report looks like a row of data to any consumer that does not know to skip it, so a wrong total could be read as a real figure with no sign that something had gone wrong.

**Write diagnostics to a log file.** A log file keeps the terminal clean. However, a user who runs a command and sees no output would not know whether it succeeded or where a problem occurred. It also adds a file that must be located, rotated, and explained, for a tool whose data file is already its only persistent state. Diagnostics belong in front of the person who caused them, at the moment they occur.

**Add a flag that suppresses messages.** A quiet option would let scripts request clean output on demand. But it places the burden on every caller to remember the flag, and a script that forgets it receives mixed output, with the mistake showing up only later when the data is read incorrectly. The default would still be wrong for pipelines, and the flag would hide the problem rather than fix where messages go.

## Consequences

Scripts and pipelines can read the standard output of any command as data without filtering, and redirecting that output to a file captures only the results. Diagnostics still appear on the terminal even when output is captured, so a user who redirects output still sees a problem.

Anyone adding new output must decide which stream a message belongs to. Anything a caller might parse goes to standard output; anything that explains a problem or reports status to a person goes to standard error. Tests that check command results should compare standard output on its own, and a test that expects a diagnostic in the results should be reviewed, since the message probably belongs on the other stream.

Users who wrote scripts against earlier output, which mixed the two streams, will see their captured output change. That change should be called out in the release notes so they can adjust those scripts.
