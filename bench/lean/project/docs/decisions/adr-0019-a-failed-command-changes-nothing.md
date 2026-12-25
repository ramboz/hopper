---
status: accepted
---

# ADR-0019: A failed command changes nothing

## Context

`tally` keeps expenses in a plain file, and three commands work against it: add, list and report. A command often takes more than one piece of input, and any of them can be wrong. Until now a command wrote as it went, so a problem found partway through left the file holding whatever had been processed before it. The person running the command saw an error, but the log held some of the expenses and not others.

The problem showed up in a script. The script called `tally add` for a batch of expenses and stopped halfway through. The expenses before the stop were in the log and the rest were not. The author fixed the cause and ran the script again. It appended the whole batch from the start, so the expenses from the first run were logged again. Nothing in the log showed that the first run had been partial, and the second run's output said nothing about the first.

The fault lies in the order of work. Checking input and writing to the file were interleaved, so the log reflected how far a command had got rather than what was asked of it. Nobody reading the log could answer whether a given run had taken effect. Scripts rely on this most, because they usually decide whether to retry from the exit status alone. An interactive user has the same trouble in a milder form: after an error, they cannot tell which lines landed without reading the log by hand.

## Decision

A command checks all of its input before it writes anything. If any part is wrong it writes nothing at all, prints one line starting with `tally:` on standard error and exits 1. Wrong options exit 2.

## Options rejected

Keep what worked and report the rest. The command writes every valid item and prints a message naming the ones it refused. This keeps the work already done, but a rerun then logs the valid items again, which is the failure this record describes. The caller would have to track which items were written, and a script that does not do so is no better off than before.

Ask the person what to do. On a bad item the command could prompt for skip, abort or fix. This suits a terminal but not a script, where nobody is present to answer and the prompt either blocks or consumes whatever comes next on standard input. It also makes the outcome depend on the answer typed rather than on the input given, so the same command can leave different results on separate runs.

Write as you go and roll back on failure. The command appends each item and, if a later one is wrong, removes what it added. This looks equivalent, but a crash, a kill or a full disk partway through the rollback leaves the log in the same half-written state, and the command has no record to recover from. Undoing an append also rewrites the file, so a failure can damage lines that were already there.

## Consequences

A caller can trust the log's state after any run. A command either takes full effect or leaves the file as it was, so a script that sees exit status 1 can rerun the same command without creating duplicates. Scripts therefore need no cleanup step after a failure. The cost is that one bad part refuses the whole batch, and the person must correct the input and submit all of it again. Because nothing is written on failure, rerunning the command after a fix is safe. Errors appear as a single line on standard error, which keeps output predictable for scripts, but it carries less detail than a person might want when a long batch fails. Any check that fails is reported with that same line, so the output does not depend on which part was wrong. Usage mistakes exit 2 and data mistakes exit 1, so a caller can tell a wrong invocation from wrong values without reading the message.
