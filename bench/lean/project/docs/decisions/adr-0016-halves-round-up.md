---
status: superseded
superseded_by: ADR-0039
---

# ADR-0016: Halves round up

## Context

Expenses in tally arrive in two ways: a user types an amount that may be in a foreign currency and needs converting, or a split or share is computed by dividing a total. Either operation can produce a value with more than two decimal places, and money recorded that way cannot be summed reliably against the cent amounts a person sees on a receipt or bank statement. The early implementation kept these values as binary floating-point numbers and rounded only when a report was displayed. That looked harmless until a report total disagreed with the sum of the individual lines printed beside it by a cent, and the disagreement grew as entries accumulated. Floating-point representation makes some decimal values, such as 0.1, inexact, so even exact-looking halves could land on either side of the boundary depending on how they were computed. The stored figures were therefore not the figures the user would reconcile against, and the mismatch came from the arithmetic rather than from any single bad entry.

The fix is to decide the representation at the point where a value is created. Each expense is rounded to whole cents as soon as it is converted or divided, and halves always round up. Once rounded, the stored value is the value everything downstream uses, so listings, totals and reports agree with one another by construction. Rounding up on halves matches the way people usually round a figure on paper, and the rule is applied uniformly so that the same input always yields the same stored amount. This decision covers only the moment of rounding and the direction on ties.

## Decision

Each expense is rounded to whole cents as soon as it is converted or divided, with halves always rounded up.

## Options rejected

Round-half-to-even, the default in Python's `round`, sends 0.125 to 0.12 and 0.135 to 0.14. The rule is statistically unbiased over large samples, which is its appeal. For an expense log it is the wrong property: a user checking a receipt sees a cent disappear on some half-cent entries and not others, with no pattern predictable from the amount alone. The rule is also harder to explain in the documentation. Rejected.

Dropping fractional cents never rounds anything up, which is simple to state and to implement. It does understate every expense that is not already a whole cent. Splitting 10.00 three ways records 3.33 per person, so the recorded parts total 9.99 and the missing cent is lost on every division that does not come out even. Across a year of shared costs those losses accumulate into a gap the user would notice against their own bank statement. Rejected.

Keeping exact decimal values and rounding only at output avoids early rounding, but the stored amounts are then never the amounts anyone actually paid. A listing that rounds each line and a total that rounds the exact sum can differ by a cent, which reproduces the original fault. The file would also need a reader to know which rounding the report applied, so the correct amount would live in the reporting code rather than in the value. Rejected.

## Consequences

Every stored expense is a whole number of cents, so listings, totals and reports add the same figures and agree with one another without any extra reconciliation step. The rounding is part of the value itself, so anything that reads the data gets the same amount regardless of how it is displayed. Anyone reading the file directly sees values that already match what the report prints.

The cost is that some amounts will differ by a cent from a calculation carried out at full precision, and a person who recomputes a split on a calculator will sometimes see a difference. Those differences are expected and are not defects in the rounding. Rounding halves up also biases totals very slightly upward across many entries. That bias is accepted in exchange for one rule that can be stated in a sentence and explained to a user without reference to floating-point behaviour.
