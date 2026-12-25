---
status: accepted
---

# ADR-0001: Long options only

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and the program offers three commands: add records a new expense, list prints the stored entries, and report summarizes totals by category. One person uses the tool, usually from an interactive shell and occasionally from scripts. Its command surface is deliberately small, so option handling comes up in most changes to the argument parser.

Many command-line tools offer two spellings for the same flag: a single hyphen followed by one letter, and a double hyphen followed by a word. The first prototype followed that convention and accepted both forms for every option. That prototype raised a practical problem. Once a short form exists, each option needs a letter, and the obvious letters for amount, category, date, and note collide with one another and with the built-in help flag. Someone then had to decide which spelling appears in the help output, which appears in the README, and which one scripts should depend on. Each choice was small, but together they left contributors remembering two names for every option.

This decision settles the question for tally. Options are written in long form only, so each option name is spelled out in full in the code, the help text, the documentation, and shell history. The tool is used a few times a week, so the time saved by typing less is small compared with the value of having one name to remember and search for. Reviewers reading a diff can also tell at a glance which option a line of code handles, without consulting a table that maps letters to names.

## Decision

Options have a long form only. There are no one-letter options.

## Options rejected

**Accept both spellings.** Supporting a short and a long form for every option is the common pattern in Unix tooling, and the argument library used by the project makes it almost free to implement. The cost appeared in documentation and tests. Each example had to be shown twice, or readers had to learn which letter maps to which word, and every option needed tests covering both spellings. The benefit was mostly for people who type quickly, and that benefit is small when the tool is used a few times a week.

**Single letters only.** Letter-only options would keep commands short, but tally has more meaningful options than there are sensible letters, so names would turn cryptic. A line recording a payment would read as a string of unexplained flags to anyone who opened it months later, and reviewers would have to look up each letter before judging the change.

**Short forms for common options only.** Giving only the most frequent options a letter would keep everyday commands quick while leaving rare options spelled out. That mix still forces a choice about which options earn a letter, and it would make the help text list two kinds of names, which the project wanted to avoid.

## Consequences

Commands will be longer to type, and people who have used tally from habit will notice the extra characters. Examples in the documentation, the help output, and shell history will all use the same spelling, so text copied from one place works in another. Each option appears once in the parser table, and a new option needs only one name, so there is no letter to check for collisions when a feature is added. Anyone who has written short forms into a personal alias or script will need to rewrite them by hand. Because no option has a shorter alternative, the choice of name matters more: a weak name cannot be hidden behind an abbreviation, and renaming an option later will break any script that depends on it. Reviewers will also read option names directly rather than decoding letters, which makes changes easier to judge. Help text stays readable at a glance, although it grows wider as options are added.
