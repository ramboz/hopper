---
status: accepted
---

# ADR-0037: One module per concern

## Context

`tally` is a small command-line expense log written in Python. Each entry is stored as one JSON object per line in a plain text file, and the program offers three commands: `add` records an expense, `list` prints the stored entries, and `report` summarizes them. The project began as a single script. For the first few weeks that was fine, because the whole program fit on one screen and anyone could read it top to bottom. The early version handled argument parsing, file access, amount and date conversion, totals, and terminal output in one place, with each command function calling directly into the others.

That arrangement became hard to live with once the commands started to change. Adjusting how the report grouped entries meant reading through code that also opened the file and formatted lines, so a small edit to one concern regularly broke another. Testing was the worst part. Checking a total required either running the whole program against a real file or patching functions that were tangled together, and the tests that resulted were slow, fragile, and hard to read.

Parsing had no clear home. Amounts and dates come in from the user as text and also come back out of the file, and the same conversions were repeated in several functions with small differences. Changing how a date was displayed meant hunting through every command that printed one. A reader could not tell which function turned text into a value and which turned a value back into text, so problems were usually found by reading output rather than by reading code.

The layout chosen for the rewrite gives each kind of work one obvious place, and makes the boundaries between those places visible from the directory listing alone. Future contributors should be able to find where each responsibility lives without reading the whole program.

## Decision

`cli.py` reads options and prints, `store.py` reads and writes the log, `report.py` computes, `money.py` and `dates.py` parse and show.

## Options rejected

**Separate packages per command.** Each command would get its own directory containing its parsing, storage, and output code. This keeps each command easy to find, but it reproduces the duplication we set out to remove. The file would be opened in three places, and a change to how lines are read would have to be made and tested three times.

**A single shared helper module.** Keeping a small set of files and putting all shared helpers in one place looks tidy at first. It was rejected because the shared module becomes a dumping ground. Functions that read the file, convert amounts, and format output would sit beside report arithmetic, and nothing in the names would tell a reader which concern a function belongs to.

**A plugin registry for commands.** Each command would register itself with a central dispatcher and declare its own handlers, so new commands could be added without touching existing code. The tool has three commands and no plans for more, so the indirection would cost readability for no present benefit. A registry also hides which module performs which work, which is the opposite of what this layout is meant to show.

## Consequences

Each concern has one module, so a reader who wants to know where amounts are parsed opens one file. Changes to the file format are confined to the storage code, and changes to report arithmetic no longer require touching terminal output. Tests can exercise report calculations directly with plain values, without a file or a terminal, which should make the suite faster and easier to read.

The cost is more files and more imports. A single command now passes data through several modules, and a reader following one command must move between them. Some logic will sit on the boundary between two modules, and deciding which side owns it will take judgment. Contributors will be tempted to drop a quick helper into whatever module is open, and that habit is how the separation would erode over time.

The layout is also easier to explain to someone new. The module names say what each file does, so the program does not need to be read in full to learn where a responsibility lives.
