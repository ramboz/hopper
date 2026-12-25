---
status: accepted
---

# ADR-0004: Amounts are whole cents, never floats

## Context

tally is a small command-line expense log written in Python. It stores one JSON object per line in a file, and three commands work on that file: add, list and report. Every amount it handles has to be exact, because a report that disagrees with the entries behind it is of no use to the person reading it.

The difficulty lies in binary floating-point numbers. A float cannot hold 0.10 exactly, since the nearest value it can store is slightly off, and most decimal fractions suffer the same problem. A single amount may print correctly, yet the errors accumulate as values are summed. Such errors are hard to spot in a short list, which is why they went unnoticed until a full month had been summed. An early version of tally used floats for amounts, and its totals lost cents across that month of entries. The mismatch with the bank statement was traced to the number type, not to any one calculation.

The problem is structural, so a local fix would not hold. Any float that exists on the path from input to output, even briefly during parsing or conversion, can reintroduce the error. Amounts therefore need a representation that stays exact from the moment a value is read to the moment it is printed. Python offers integers, Decimal and Fraction, and each can do this without binary rounding. Choosing one exact type for all amounts keeps the program's arithmetic consistent and easy to reason about. Totals are where users first noticed the damage, which is why the decision concerns the whole program rather than the report command alone.

## Decision

Every amount is an integer number of cents, from parsing to output. No `float` touches an amount, not even for a moment while parsing or converting; use `int`, `Decimal` or `Fraction`.

## Options rejected

**Floats rounded at the end.** The program would keep floats throughout and round each total to cents just before printing. This is the least work, and for small sums the output looks correct. The errors do not disappear, however; they are only hidden until the totals grow. On large amounts, the rounded total can differ from the sum of the displayed entries by a cent or more, and rounding once at the end cannot undo error already accumulated in the running figure. The early version showed that people notice the problem in totals, so hiding it at display time would only postpone the failure.

**Storing amounts as decimal strings.** Each amount would be kept as its text, such as "12.50", and parsed whenever it is needed. This keeps the file readable and puts no float in storage. The cost is that every sum must parse the strings again, so arithmetic repeats conversion work and parsing code spreads across every command that touches money. Each parse is another place where a format mistake could slip in, and the stored text does not itself guarantee that the value is exact. It also means the same amount exists in two forms, which invites disagreement between them.

## Consequences

Amount handling becomes one consistent path. Every command that reads, sums or prints an amount works with the same exact representation, so a reviewer can check the program for float use by examining amount-related code rather than tracing each conversion. Reports will agree with the entries they summarise, which is the property users care about most. Tests for totals can compare exact values instead of values within a tolerance.

The cost is that developers must choose an exact type on purpose and cannot reach for a float literal out of habit, and some arithmetic reads less naturally than it would with floats. Any future feature involving money inherits this constraint and must be built on integer, Decimal or Fraction arithmetic from the start. Because the decision covers the whole program, one float reintroduced during a parsing step would undo the guarantee for every total that follows it.
