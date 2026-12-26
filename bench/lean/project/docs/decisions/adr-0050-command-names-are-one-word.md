---
status: accepted
---

# ADR-0050: Command names are one word

## Context

tally is a small command-line expense log written in Python. It stores its data in a single file, one JSON object per line, and exposes three subcommands: add records a new expense, list prints stored entries, and report summarizes them by period. A single person typically runs it from a shell, so the verbs they type are the most visible part of the interface.

Early drafts of the parser accepted names built from phrases or hyphenated compounds, such as add-expense or show-all, because the first contributors wanted each name to describe its action in full. Those names were slow to type and inconsistent with one another. One command used a verb, another a noun, and a third combined both. Help output became hard to scan because the names did not group together, and tab completion offered several near-duplicate options for the same intent.

Command names also appear in shell aliases, in scripts that people write around tally, and in every example in the README. Each extra word or separator is repeated in all of those places. Documentation has to be kept in step with the parser, so a longer name is one more thing to update whenever it changes.

The three existing commands already fit a single-word pattern, so adopting a convention does not require renaming anything users depend on. The open question was what future contributors should reach for when they propose a new command. Without a shared convention, each contributor would answer that differently. The team wanted a rule that was easy to remember, cheap to type, and simple to check during review, so the interface would stay consistent as it grows.

## Decision

A command is a single lowercase English word.

## Options rejected

**Hyphenated or multi-word names.** This option keeps names fully descriptive, so add-expense or show-all would need no explanation. It was rejected for the reasons given above: the names are slower to type, they vary in form from one command to the next, and they produce more near-duplicate completions. It also gives contributors no guidance. Two people asked to name the same command would likely produce different phrases, and nothing in the convention would tell a reviewer which one to accept. Limiting each name to one English word removes that choice, because there is only one shape to pick from.

**Nested subcommands.** A second option was to group commands under a shared noun, so the interface reads as expense add, expense list, and expense report. This keeps each action name short and gives related actions a common prefix. It was rejected because tally has three actions and one object, and the extra level adds a word to every invocation without adding information. It also complicates the parser, since each level needs its own help text and its own dispatch logic. The benefit of grouping only becomes clear once the number of commands grows well beyond what this tool is likely to need.

## Consequences

Contributors proposing a command must choose one lowercase English word. Reviewers can check this at a glance, and the help output for the whole tool stays uniform. Longer explanations move into the help text and the README, where they can change without altering what users type.

Some useful actions will be hard to express in one word, so contributors will sometimes pick a term that is slightly less precise than they would like. The definitions of those terms live in the README, which keeps the chosen word from being ambiguous to a new reader. Existing commands are unaffected, so no migration is needed.

The convention is short and easy to apply, but it will eventually face pressure as the tool grows into areas where single words collide. Revisiting it at that point would be a new decision, not an exception to this one.
