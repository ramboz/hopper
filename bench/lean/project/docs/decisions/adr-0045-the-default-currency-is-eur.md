---
status: accepted
---

# ADR-0045: The default currency is EUR

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and the program offers three commands: add records a new expense, list prints the stored expenses, and report summarizes them. The people who use it are mostly individuals tracking their own spending, and nearly all of their expenses are paid in euros. Requiring every user to name a currency on every add command would make the common case noisier without making the stored data more accurate. Early users were all in one country, which made euro the obvious starting point.

The `--currency` flag exists because some expenses are genuinely incurred in another currency, so the tool must let a user record one. The unresolved question was what an expense means when the flag is absent. An empty currency field would leave report totals without a defined unit, since a sum across entries that name no currency cannot be interpreted. A fixed default gives every entry a currency and keeps the stored data uniform, at the cost of an assumption that the user must know about.

The tool does not convert between currencies and has no exchange-rate source, so it cannot tell whether two amounts are comparable. Its users are expected to be the same people who wrote the expenses, which means they already know which currency a given line is in. The decision therefore concerns the common path only: the most frequent entry should need the least typing, and anyone recording something else has an explicit flag to reach for.

## Decision

Without `--currency`, an expense is in EUR.

## Options rejected

**Make the flag mandatory.** Require `--currency` on every add so that each entry states its currency explicitly. This removes any ambiguity from the stored data and is the most defensible option on paper. It was rejected because it adds a required argument to the most common command. Every quick entry would become slower for a benefit that matters only when a user mixes currencies, which the people this tool is built for rarely do. Its cost falls on every user, including those who never need anything but the default.

**Store an empty currency when the flag is omitted.** Leave the field empty and let reports decide what to do. This keeps the stored data faithful to what the user actually typed. It was rejected because reports would need a special case for entries without a unit, and every other program that reads the file would inherit that burden. Deferring the decision to reporting code spreads the problem rather than solving it. A total across such entries would also be hard to describe in a single sentence to the person reading it.

**Infer the currency from the environment.** Take the currency from the system locale or a configuration file. This avoids typing and follows the user's existing setup. It was rejected because the inferred value changes when the machine moves or the locale is edited, so the same command could store different currencies on different days. Silent changes of that kind would corrupt totals without producing any visible error. A user who never notices the change would have no reason to suspect their totals.

## Consequences

Users who add an expense without a flag get euros, and reports over those entries mean what they appear to mean. The help text and the single assumption it encodes are the only things a new user needs to learn before using the tool. Expenses in other currencies require the flag on every such entry, so a user who records mostly foreign spending will type it often and may find the default more of a nuisance than a convenience.

Because the default is fixed in code, changing it later would alter how future commands without the flag are recorded. Any such change would need to be treated as a compatibility decision rather than a quiet edit, and it should be announced in the release notes before it takes effect.

The decision is simple to explain and to test. It also removes a branch from the add command that would otherwise need its own handling in every report.
