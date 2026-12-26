---
status: accepted
---

# ADR-0001: Percentages once, in steps of five cents

## Context

The harbour kiosk's till has no coin under 0.05, and receipts rounded per person didn't add up to the total.

## Decision

Money is whole cents; fares go in steps of 0.05; a percentage is taken once of the whole amount and rounded to the nearest 0.05, halves up.

## Options rejected

- Rounding per person (totals differ from the quote).
- Decimals with full precision (the till can't pay them out).
