---
status: accepted
---

# ADR-0051: No budgets

## Context

tally is a small command-line expense log. Each expense is stored as one JSON object per line in a single file, and three commands work on that file: `add` appends an entry, `list` prints entries, and `report` summarizes totals. The tool exists so one person can keep a record of what they spent without setting up a spreadsheet or a personal finance application.

Early discussion raised the idea of letting users define monthly budgets so that `report` could show how much of each budget remained. The request came from people who wanted the tool to answer "am I overspending?" rather than only "what did I spend?" That is a reasonable feature for a finance application, and several users asked for it.

The project's purpose is narrower. tally records what happened. Whether spending is too high depends on income, savings goals, and circumstances the tool cannot see. Adding budgets would require a second store for plans, a way to attach plans to periods, and a new output format for `report` that reads differently from its current totals. Each of these adds surface area to a tool meant to stay small enough to read in one sitting.

The decision is therefore that tally doesn't compare spending with a plan. `report` shows what was spent, grouped as it is today, and any comparison is left to the user or to other tools that read the file.

## Decision

tally doesn't compare spending with a plan.

## Options rejected

**A separate budget file.** A second file would hold monthly limits per category, and `report` would read both. This leaves the expense log untouched, but it creates two sources of truth that can drift apart. It also means `report` must handle every combination of one file present and the other missing. It was rejected because it doubles the state the tool has to load and validate.

**A warning on `add`.** `add` would compare each new entry with the current month's total and print a warning when a limit is crossed. This places a judgment in the write path, so a command that only records data would start producing messages about planning. It also forces `add` to load the plan on every call. It was rejected because recording should not depend on a plan.

**Budgets stored in the log.** A budget could be appended to the log as a special line, and `report` would pair it with spending. This mixes plans with facts in one file, so every reader of the log would have to filter out lines that are not expenses. It was rejected because it weakens the log as a record of what happened.

## Consequences

Users who want budget comparison will need to do it themselves, for example by exporting `report` output into a spreadsheet or a short script. The tool will not answer "am I over budget?" directly, and some users will look for that elsewhere. This is accepted as a deliberate limit.

In return, `report` stays focused on totals, and its output remains simple to specify and test. The log holds only spending, so any program that reads it can treat every line as an expense without checking for exceptions. The code paths for `add`, `list`, and `report` do not need to know anything about plans, which keeps each command's behavior easy to explain.
