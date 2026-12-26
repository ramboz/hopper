---
status: accepted
---

# ADR-0042: No interactive prompts

## Context

tally is a small command-line expense log. Each expense is stored as one JSON object per line in a single file, and three commands work on that file: `add` records an expense, `list` prints stored entries, and `report` summarises spending. People run it from a terminal, but they also run it from shell scripts, cron jobs, and shell history, so its behaviour has to be predictable for someone typing at a prompt and for a program reading its output.

Early on, we discussed whether tally should fill gaps by asking. Running `tally add` without an amount could show a prompt, and a similar prompt could confirm a destructive action or offer a menu of categories. Prompts look friendly in a demo, and early testers who struggled to remember the flags asked for them.

The difficulty is that a prompt is a second input channel. It blocks until a person answers, so a script that omits an argument would hang instead of failing. Output captured through a pipe could contain prompt text mixed in with the data. Tests would need to feed standard input, and every command would have a branch that depends on whether standard input is a terminal. Each cost is small alone, but together they make the tool harder to script, test, and reason about.

The benefit is modest. The option parser already knows which arguments are required and can report exactly what is absent, and the usage text documents the rest. The decision below applies to the whole tool rather than being settled command by command.

## Decision

tally never asks a question. A missing value is an error from the option parser.

## Options rejected

**Prompt only when standard input is a terminal.** This keeps scripts safe by skipping prompts when no person is present, but it makes each command behave differently depending on how it was launched. The non-interactive path is the one least often seen by the people who write the code, so its failures would surface late and in production. We would also have to keep two behaviours consistent across every command.

**Add an opt-in `--interactive` flag.** An explicit flag makes the interactive path easy to find and avoids surprising scripts. However, every command would need to support two modes, the test matrix would double, and the help text would have to explain two ways of doing the same thing. The cost to maintain both paths outweighs the convenience.

**Prompt with default answers.** Filling a missing value with a default would let the command finish without waiting. The trouble is that the default is chosen silently, so a missing value could quietly produce a record the user never intended. A visible error is more honest than a plausible guess that nobody reviews.

## Consequences

Every tally command either completes or exits with an error from the option parser. No command waits for input, so scripts can call tally without timeouts or redirected standard input, and tests need no fake input. Output stays clean for piping because prompt text never mixes with data.

The usage text now carries the burden that prompts would have shouldered. Users have to learn the flags, and the error for a missing value should name the option and show the relevant usage line. Some people will find this less friendly than a guided flow, and we accept that trade-off.

Future features that seem to need a question, such as a confirmation before a destructive action, must instead be expressed as an explicit flag or a separate command. Contributors should treat any request for a prompt as a design change that needs its own discussion rather than a small addition.
