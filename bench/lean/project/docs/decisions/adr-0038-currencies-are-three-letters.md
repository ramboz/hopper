---
status: accepted
---

# ADR-0038: Currencies are three capital letters

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and three commands operate on that file: add records an expense, list prints the stored expenses, and report totals them. Every expense carries a currency, and report groups its totals by that currency, so the program has to decide what a valid currency value looks like before any code depends on it.

The tool serves one person who keeps personal and occasional small-business spending. Receipts arrive in whatever currency the merchant used, and the user travels often enough that the set of currencies is not fixed in advance. tally never converts between currencies. The currency field is only a label that keeps totals separate and readable, so the question is how strict the label must be, not how it is priced. A reader of a log should be able to tell at a glance which currency a line uses, and the three-letter form is what most people already see on bank statements and receipts.

The project is deliberately small. It has no database, no network access, and no dependencies beyond the standard library. A rule that depends on a reference table would bring a data file to maintain, a source to keep current, and an update step whenever the standard changes. The currency check should be something a reader can verify by looking at a single line of code. The check is a pattern, not a lookup, so it needs no maintenance.

## Decision

A currency is any three capital letters. tally has no list of real ones.

## Options rejected

Checking each currency against the ISO 4217 list was the most obvious choice, since it is the standard that banks and accounting software use. It would reject typos such as a made-up code, and it would make the report's currency values match official names. The cost is a bundled table that must be updated whenever the standard adds, withdraws, or renames a code. Some currency codes in everyday use are absent from the list or appear only under older codes, so a correct entry could be wrongly refused. A table that is wrong in either direction is worse for a personal log than no table at all, because the user would then have to work around refusals of entries that were already correct.

Accepting any text as a currency label was the simplest option and needed no rule at all. It would let the user write whatever they like, including full names such as "euro" or symbols such as "€". The problem is that the report would then treat "EUR", "eur", and "Euro" as three different currencies, splitting totals that should be combined. Nothing in the file format or the reporting code would catch the difference, so the mismatch would go unnoticed until a total looked wrong. Tightening the rule later would mean deciding what to do with existing entries that already break it, which is harder than settling the question now.

## Consequences

Currency values are checked against one pattern: three capital letters. The check is a few lines of code with no data to maintain, and it behaves the same on every machine and in every year. It also means any three capital letters are accepted, including codes that match no real currency, so tally will not catch a mistyped code that still fits the pattern. Totals are grouped by the exact three-letter label, so a reader of the report can see at once which currency each total belongs to. Because tally has no idea which codes refer to the same money, it never merges or converts them, and users who record amounts in several currencies get one total per label. Anyone reviewing the code can confirm the rule by reading the single check. Any future need for real currency validation or conversion would require its own decision, and would likely add a reference table that this decision deliberately avoids.
