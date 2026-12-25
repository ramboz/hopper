---
status: accepted
---

# ADR-0054: No progress bars

## Context

Tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and three commands operate on that file: add appends a record, list prints the records, and report totals them. People use it interactively in a terminal, and they also call it from shell scripts that pipe its output into other tools.

Some commands read the whole file before they can print anything, so on a large log there is a short pause before output appears. A progress bar was proposed to cover that pause, so that a user could see the program was working rather than hung. The proposal came up during review of the first working version, and the team needed to settle whether tally should show feedback of this kind at all.

The decision is: Commands print nothing until they have a result.

The log is expected to stay small, a few thousand lines for one person, so the pauses are brief in practice. The output also has to remain clean for scripts. Any extra text written to standard output would be mixed in with the data a caller expects, and a progress indicator written to the terminal would need detection logic so it could be suppressed when output is redirected. Each of those additions adds code and edge cases to a tool whose main value is that it stays simple. Writing that logic would be straightforward, but it would also have to be maintained and tested alongside the commands themselves. The team weighed that cost against the benefit, which is small for a log this size.

## Decision

Commands print nothing until they have a result.

## Options rejected

Draw a progress bar on standard error while the file is read. Standard error is separate from standard output, so scripts reading the results would not be affected. The approach still needs a check for whether standard error is attached to a terminal, because the bar is noise in a log file or a captured stream. It also draws for the brief moment a quick command runs, producing flicker that adds little value. The team judged that the added detection and drawing code was not justified by the pauses involved.

Print a status line to standard output every few hundred records. This is the simplest way to show activity, but it places text into the stream that scripts consume, so every caller would have to filter it out before parsing. It also means a command writes partial output before it knows its result, which is exactly what the decision rules out. A user who pipes the output to a file would find progress text mixed into the data.

Run a spinner in a background thread. This adds concurrency to a program that has none, and the thread has to be shut down cleanly whenever the command ends. The complexity is out of proportion to a pause lasting a fraction of a second.

## Consequences

Commands in tally now stay silent until they finish. A person who runs report against a very large file sees nothing for the duration of the read, and the tool gives no sign that it is working. At the file sizes the project expects, that pause is short enough to accept. In return, everything a command writes is its result, so scripts can consume the output without filtering, and tests can compare complete output strings without accounting for progress text or terminal detection. The code stays smaller because no component has to decide when feedback is appropriate. Maintainers reading the code will also find one consistent rule for every command, which removes a class of questions from review. This keeps the commands easy to compose in pipelines, since each one behaves the same way regardless of how long it runs. Should log sizes grow well beyond what is expected today, the pause will lengthen, and the team would then need to weigh the trade-off again with real measurements in hand.
