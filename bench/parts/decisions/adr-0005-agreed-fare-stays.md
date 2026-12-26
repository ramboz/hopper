---
status: accepted
---

# ADR-0005: The agreed fare stays

## Context

We raised fares in spring and charged people who had already booked; most disputes were lost.

## Decision

A booking and a waiting entry keep the rates of the day they were made, and all later sums start from those. Only a move to another sailing agrees a new fare.

## Options rejected

- Working the fare out from today's table when needed.
- Storing only the total (part refunds couldn't be worked out).
