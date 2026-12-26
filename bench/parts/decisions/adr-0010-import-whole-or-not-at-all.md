---
status: accepted
---

# ADR-0010: An import goes in whole or not at all

## Context

Half of a file once went in, and nobody could tell which half.

## Decision

All lines are checked before anything is written; one bad line stops the file.

## Options rejected

- Skipping bad lines with a warning.
- Writing line by line.
