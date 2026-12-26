---
status: ready
---

# Spec 006: hopper stops less often

## Why

The demo and its first reader showed where a run ends though it needn't: a model that is too weak for one slice, a pull request that waited while main moved on, a check that GitHub cancelled, a tool that is
missing and that only `run` notices, and tests that start a server.

The owner on 2026-12-26: "I'd do 2 Sonnet runs and escalate to 2 Opus ones if it fails" and "I'd also spend some time working on the gaps you identified so we improve the demo overall". The coordinator
marked the slices `ready` under these lines.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [Two more tries with a stronger model](slice-01-escalate.md) | servo 055-07 |
| 02 | [A pull request that is behind main is brought up to date](slice-02-behind.md) | 01 |
| 03 | [A cancelled check is started again, and `status` says what is missing](slice-03-small-stops.md) | 02 |
| 04 | [Tests that start a server](slice-04-local-server.md) | 01 |

They are built on `v0-lean` by one builder after the other, as all of them change `hopper/run.py` or `hopper/project.py`.

## Size

At most 1200 lines of Python in `hopper/`, without empty ones, in place of 1050. It has 998. The test that holds the limit changes with slice 01, and so do the pages that name it.

## Not in scope

- Solving a conflict with main. hopper says that there is one.
- Linux, several projects in one repo, other forges, other agents.
