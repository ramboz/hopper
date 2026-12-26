---
status: accepted
---

# ADR-0008: A finished day's cash figure is final

## Context

The accountant enters each day's cash report the next morning and never looks at that day again.

## Decision

Every movement of money is an entry with the moment it moved, entries are never altered or removed, and the report for a finished day gives the same figures whenever it's printed.

## Options rejected

- Correcting the original entry (last month's books no longer matched).
- A separate closing step (forgotten at weekends).
