---
status: accepted
---

# ADR-0032: The log's path is in the environment

## Context

Tally is a small command-line expense log written in Python. It supports three commands: add an expense, list recent expenses, and produce a report. Its storage is a plain text file in which each line holds one JSON object. This keeps the format easy to inspect, diff, and repair by hand.

The first version fixed the location of that file in the source code, as a constant pointing to a single path in the user's home directory. That worked for one person with one ledger, but it breaks down quickly. A user who wants a separate log for a household budget, a client's expenses, or a trial run has to edit the program or copy it. Scripts that call tally cannot choose a file without changing the code they depend on, and tests that want an isolated file end up writing to the real one.

Users already expect command-line tools to take their settings from the environment, as git, editors, and many shells do. A setting like that can be exported once in a shell profile, set for a single invocation, or supplied by a wrapper script, without touching the program.

The decision therefore moves the path out of the code. The environment variable `TALLY_FILE` names the log. When it is not set, tally uses `tally.jsonl` in the current working folder. The folder default keeps a fresh checkout simple to try, and the variable gives every other location one documented way to be chosen.

## Decision

`TALLY_FILE` names the log. Without it, the log is `tally.jsonl` in the current folder.

## Options rejected

Keeping the path as a constant in the source would be the smallest change. It is also the status quo, and it is the reason this decision is needed. Changing the location means editing and reinstalling the program, which is unreasonable for someone who only wants a second ledger for a trip. Tests would still need a special case to avoid touching the real file.

A global `--file` option would make each invocation explicit and needs no new mechanism. Its cost is repetition. Every command, alias, and script must carry the flag, and a user who forgets it silently writes to the default log. An environment variable reaches a whole session at once, so a shell can be pointed at a different ledger in one step, which a per-command flag cannot match.

A configuration file such as `~/.tallyrc` would let users set the path once, outside the shell. It adds a second file to find, parse, and document, along with a question about how it interacts with the environment. For a tool this small, that is more machinery than a single variable needs. The setting would also be harder to see from a prompt than a variable that can be printed with one command.

## Consequences

Callers can now choose a log without changing the program. A shell profile, a wrapper script, or a single prefixed command can point tally at another file, and tests can use a temporary path to keep real data untouched.

The default leaves the simplest case unchanged: someone who runs tally in a project folder gets a log there with no setup. Because the default depends on the current folder, the same command run from a different directory reads and writes a different file. Anyone sharing a log across folders has to set the variable or always run from the same place, and the documentation should say so plainly.

The variable is now part of the program's public interface. Renaming it would break every script that sets it, so the name is fixed from this point on. Any later way of selecting the file would need its own decision.
