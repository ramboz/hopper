---
status: accepted
---

# ADR-0039: Round once, at the end, and lose no cent

## Context

tally keeps a personal log of expenses and produces summaries of what was spent. Each amount is entered as it appears on a bank statement or receipt, so it is a whole number of cents, and the totals users compare against those statements must match them. Until now the program converted each expense into a rounded value as it was entered, then added those rounded values together. Over a month of many small purchases, the totals drifted several cents away from the bank's own figures. Each individual error was at most half a cent, but the errors did not cancel out. A user reconciling the log against a statement could not tell whether a mismatch came from a typing mistake or from the tool itself.

The problem has two parts. The first is where rounding happens. Every rounding step discards information, and a value rounded early carries that loss into every later addition, multiplication, or comparison. The second is splitting. When one expense is shared among several people, dividing a whole number of cents evenly usually leaves a remainder, and rounding each share independently can produce shares that add up to more or less than the amount paid. Because shares are shown individually, a reader who adds them by hand expects them to match the bill. A report that fails this check shows a total that nobody actually spent.

Any fix must therefore address both the timing of rounding and the handling of shares. The approach taken here keeps values exact throughout a calculation and treats rounding as one deliberate step at the point where a result is shown or written to storage. Shares are produced by a fixed rule that guarantees they sum to the whole, so no cent is created or lost in the process. The reasons for this approach are easier to judge once the alternatives are visible, and those are set out below.

## Decision

Work with exact values and round once, when a result is shown or stored: to the nearest unit, halves to the even one. When an amount is divided into shares, leftover cents go one each to the first shares, so the shares always add up to the whole.

## Options rejected

Rounding each step was the existing behaviour, and it is simple. Each amount is rounded to cents when it is converted, and totals are formed from those rounded values. Its appeal is that every stored and displayed number is already in its final form. Its flaw is the drift described above. Each rounding can be off by up to half a cent, and when many amounts are combined the errors accumulate, so a monthly total can differ from the bank's by several cents. Correcting the totals afterward would hide the cause and would require a second rule to decide which figures to adjust.

Rounding halves always upward is also easy to explain and implement, and it matches the rule many people learned at school. It was considered because it settles ties without any special handling. It is rejected because it is biased. Across a large set of amounts that fall exactly halfway, every tie goes the same way, so totals run systematically high. A bias of this kind does not cancel out over time, unlike the random errors of ordinary rounding. A ledger reconciled against bank statements should not carry a systematic error into its largest totals.

## Consequences

Totals and shares will match the bank's figures exactly, apart from the single rounding applied when a result is shown or stored. A user reconciling a month against a statement should find no difference, and any remaining difference points to a data entry error rather than to the tool. Code that performs arithmetic must carry exact values through every intermediate step, and reviews should check that no value is rounded before the point where it is shown or stored.

Shares carry a visible consequence. Leftover cents go to the first shares, so the first share in an uneven split is one cent larger than the rest. This is deliberate, but it will look odd to anyone who expects identical shares. Because rounding happens once, stored values are the rounded results of exact calculations. A later change to an input must therefore be recomputed from the exact source, not from a stored rounded figure.
