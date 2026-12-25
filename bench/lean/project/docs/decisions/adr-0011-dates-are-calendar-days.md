---
status: accepted
---

# ADR-0011: Dates are calendar days

## Context

tally records expenses in a plain file, one JSON object per line, and its users think about spending in terms of days: what they paid yesterday, what the week's total was, what a month's report should include. This record concerns how an expense should carry its moment in time. The motivating case is ordinary. Someone buys a train ticket at 23:40 on a Tuesday, at home. They travel overnight, and the report is run the next morning from a different city. The expense reappeared under Wednesday, because the stored time was read against the day boundary in the zone where the report ran rather than where the purchase happened. The amount did not change and nothing was lost, but the expense landed on a different day than the person remembered, and the monthly total for the original day dropped by that amount. Nobody could have predicted from the file alone which day the expense would appear under.

The root of the problem is that a time of day carries a hidden dependence on location and on the reader. A timestamp answers "when," but tally's reports answer "which day," and the conversion between them depends on a time zone that the file would have to record and that users rarely think about when they log an expense. Once the day is wrong, every grouped total built on it inherits the error. Reports are only as correct as the stored value they group by, so a shift at entry becomes a shift in every total that follows.

## Decision

An expense has a calendar day, `YYYY-MM-DD`, and nothing finer. tally stores no time of day and no time zone.

## Options rejected

Timestamps in UTC were the obvious first candidate, and they were rejected because they do not remove the problem. A UTC instant is unambiguous as a moment, but the calendar day it belongs to depends on where the reader stands. The 23:40 train ticket becomes a next-day expense for anyone reading in a zone east of the purchase, and the file would still not say which day the person meant. Storing UTC moves the boundary rather than fixing it.

Local timestamps with a stored UTC offset were considered next. This keeps the day the person experienced, since the offset records where the purchase happened. It was rejected because it asks every entry to carry a zone detail that most users never see, it complicates the line format for every command, and the report must still decide how to group across offsets when expenses are logged in different places. The extra precision is paid for on every write and gives the report nothing it needs.

A naive local timestamp with no zone, such as `2026-03-14T23:40`, was rejected last. It reads naturally, but a file that mixes entries from different travel locations cannot say what a bare clock time means after a trip, so the report would have to guess. Its only apparent advantage, that it looks like a plain date with a time attached, is the very reason it is unreliable.

## Consequences

Reports can group expenses by the stored date string directly. Because the value contains no clock time and no zone, a monthly total gives the same answer on any machine, in any zone, whenever it is run. Totals for a given day no longer shift after someone travels, because the date does not change with the reader's location.

The cost is that tally cannot tell apart two expenses on one date by time of day, and it cannot answer questions such as how late in the evening something was bought or how far apart two purchases were. The file cannot answer those questions, and this record accepts that. Anyone reading existing entries should treat the date as the calendar day the expense belongs to, not as a moment in time. The field is also simpler to validate and compare, since every value has the same fixed shape and sorts correctly as text.
