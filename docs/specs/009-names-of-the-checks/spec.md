---
status: ready
---

# Spec 009: servo's checks under their new names

## Why

servo's two results get names that say what is checked: `servo-tests-and-rules` in place of `servo`, and `servo-code-review` in place of `servo-review`
([servo ADR-0057](https://github.com/ramboz/servo/blob/v1-lean/docs/decisions/adr-0057-names-that-say-what-is-checked.md)). hopper asks GitHub for the first by its name. It takes the second from `servo review`, so nothing changes there.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [Both names count](slice-01-both-names.md) | |
| 02 | [A new project gets the new names](slice-02-setup.md) | 009-01, and a release of servo with its slice 057-01 |

## What doesn't count

- A commit with a run under each name, which is there only if somebody renames the job by hand: the newer one counts.
- Projects that are set up already keep the old names, and hopper doesn't ask them to change.
