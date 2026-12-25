---
status: accepted
---

# ADR-0043: Messages are in English

## Context

`tally` is a small command-line expense log written in Python. It keeps its data in a single plain file, with one JSON object per line, and offers three commands: `add` to record a spending entry, `list` to show recorded entries, and `report` to summarize totals. The tool is used by a small group of people who share a household budget and who work in mixed language environments. Some use a French locale on their machines, others English, and a few read the output on phones or pipe it into spreadsheets.

Until now the program's text has been written by whoever touched a given command, so the wording has drifted. Some messages have been translated into French, and a few come from the standard library in whatever language the system locale selects. This makes the output inconsistent and harder to search, harder to paste into bug reports, and harder to document accurately. Contributors have also had to guess which language a new message should use, and reviews have repeatedly stalled on that question rather than on the code itself.

The project has no localization framework and no translation files. Adding one would be a significant dependency for a tool of a few hundred lines. Maintainers need a single, stated rule about the language of everything the program prints, so that future changes do not reintroduce the drift.

The decision is that all output is in English and is not translated.

## Decision

All output is in English and isn't translated.

## Options rejected

The first option considered was full localization with `gettext`, keeping message catalogs for each supported language and selecting one at runtime from the environment. This would have given users output in their own language, and the standard library already supports it. It was rejected because every message would need a catalog entry, every change would need translation work, and the tool would then have to decide which language to use for values it cannot translate, such as user-entered text. The maintenance cost falls on a project with two contributors and no translators.

The second option was to follow the system locale automatically without a catalog, leaving the language to whatever the operating system reports. This was rejected because the same command would then produce different output on different machines, which is the inconsistency the project wants to remove. A locale setting also cannot be assumed to match the language a user reads in bug reports.

The third option was to leave existing messages as they are and write only new messages in English. This was rejected because it preserves the drift, keeps the French strings in place, and means anyone reading the code must check each message's language before relying on it.

## Consequences

Every line the program writes is in English, so output looks the same on every machine and can be searched, quoted in bug reports, and documented once. Contributors no longer need to choose a language for each new message, and reviewers have a single rule to check against.

The decision also keeps translation machinery out of the project. There are no catalogs to keep in sync when wording changes, and the code stays as small as it is now. The cost falls on people who read another language. They will see English text even when their system is set to French, and existing users who expect French output will need to be told about the change when it ships.

Anyone who wants localized output later can build on the current code, but that work starts from a different decision and would need its own design. Until such a decision is made, this one stands as written.
