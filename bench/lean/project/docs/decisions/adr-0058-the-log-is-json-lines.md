---
status: accepted
---

# ADR-0058: The log is JSON Lines

## Context

`tally` is a small command-line expense log written in Python. Its user is one person tracking everyday spending on a personal machine, and the tool has three jobs: add an expense, list expenses, and print a summary report. Storage is a single plain file in the user's home directory. Nothing else reads it, there is no server, no concurrent writer, and no schema history to protect.

The storage format matters more than it might appear. Adding an expense is the most frequent operation, and the most common way the file is touched outside the tool is by a person opening it in an editor or inspecting it with grep and diff when something looks wrong. A format where each entry occupies its own line makes appends cheap, keeps a damaged or hand-edited entry local to that line, and makes a diff of the file readable. Entries also carry several typed values, such as an amount, a date, and a category, so the format needs to preserve those types without the tool inventing its own parser.

The standard library already includes a JSON encoder and decoder, so the project needs no third-party dependency for this. Python's `json` module reads and writes one object at a time, which fits a line-oriented file directly. The question is therefore not whether structured data is useful, since it clearly is, but how to lay it out on disk. Because the user base is one person, the choice favours simplicity and inspectability over query power or concurrency.

## Decision

The log holds one JSON object per line.

## Options rejected

**A single JSON array.** The file would hold one JSON document: a top-level array containing every expense. This is valid JSON and the standard library handles it without difficulty, so it was the first option considered. It was rejected because appending requires reading the whole document, inserting an element, and rewriting the file, so every add touches all existing data. A crash partway through the rewrite can truncate the file, and then the entire history becomes unreadable at once rather than a single entry. Diffs also show a changed bracket or comma for each new expense, which obscures the actual change.

**A SQLite database.** SQLite would provide indexed queries, transactions, and a mature file format, and the standard library includes a driver for it. It was rejected for this scale. The reports are simple totals grouped by month and category, which a few lines of Python compute over a file of this size. A binary database also cannot be inspected with a text editor, grep, or diff, and a corrupted page is harder to recover by hand than a single malformed line. Adding a schema introduces migration questions the project otherwise avoids.

## Consequences

Appending an expense is a single write to the end of the file, and the file stays readable in an editor, under grep, and in version control diffs. Code that reads the log processes it one line at a time, so memory use does not grow with the complexity of a nested structure, and a problem in one entry is easier to isolate. Reports must read the whole file, which is acceptable at personal expense volumes but would need revisiting if the log grew large. The project keeps its zero-dependency footing because JSON support comes from the standard library. Anyone who wants to query the data with a database tool will need a small export step, which is an accepted cost. Changes to how entries are written will be visible line by line in history, which keeps review straightforward. The format also gives a durable archive: if the tool is ever abandoned, the data remains usable with any text tool or importer that understands JSON.
