---
status: accepted
---

# ADR-0049: Categories ignore case

## Context

`tally` records each expense as a JSON object on its own line in a log file. The `add`, `list` and `report` commands group expenses by category. Categories are free text: the user types whatever name fits, and nothing constrains it. In practice this produced two categories where the user expected one. An expense logged as `food` and another logged as `Food` were counted separately in `report`, so grocery totals looked smaller than they were, and `list` showed the same kind of spending under two headings.

The root cause is that category comparison used exact string equality. Free text invites small variations in capitalization, and a person typing quickly does not check what they used last time. The tool cannot rely on users to be consistent, so it has to decide how categories match.

Two constraints shape the answer. First, users want their own categories, so the tool cannot enforce a fixed vocabulary. Second, the spelling a user typed is information they may care about, so the stored value should stay exactly as entered. The decision therefore separates storage from comparison. What is written to the log stays as typed, while matching, counting and grouping ignore case. When a group is displayed, it takes the spelling used by the first expense in the log that belongs to it. This gives output a stable, predictable label without rewriting any stored data.

## Decision

Categories are free text, stored as typed. Wherever they are compared, counted or grouped, case is ignored, and a group is shown the way its first expense in the log spelled it.

## Options rejected

### Fixed list of categories

A closed set of categories, defined in configuration and checked on each add, would remove the spelling problem by construction. It was rejected because people using `tally` have different budgets and different ways of sorting their spending, and no single list fits them. Requiring a category to be added to a list before use would also turn every new kind of expense into an obstacle. A fixed list moves the cost of consistency onto the user, who must know the list in advance, and it does nothing about categories already present in an existing log.

### Lowercasing on input

Converting every category to lowercase when it is written would make `Food` and `food` identical in storage, so comparisons would need no special handling. It was rejected because it discards what the user typed. Someone who writes `UK travel` or `iPad` would see it stored as `uk travel` or `ipad`, and the original spelling could not be recovered. Lowercasing at entry also changes data at the point of writing, which makes it harder to tell later what was actually recorded.

## Consequences

`food` and `Food` now form one category in `report` and `list`, so totals match what the user expects. Stored text stays as typed, so no information is lost at entry. One comparison rule applies wherever categories are compared, counted or grouped, so the behaviour is consistent across commands.

The display label depends on the first expense in the log. If that expense is later edited or removed, the label of its group can change. Users who want a particular spelling shown must make sure it is the first one logged. Existing logs with mixed spellings are grouped on read, without being rewritten.

Variants that differ in more than case remain separate categories, so the decision does not merge names that only look similar.
