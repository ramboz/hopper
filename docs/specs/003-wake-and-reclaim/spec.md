---
status: ready
---

# 003: Waking on a schedule, and reclaiming stale claims

## Problem

hopper runs one pass and exits; something has to start it again. Each host has a
scheduler (Claude Code Routines and `/loop`, Copilot CLI `/every`, Codex automations),
and hopper's skill names them, but no recipe has been tried end to end, and the release
plan's check needs each host's recipe to start a pass.

Claims also never go away. A claim is a `hopper/<NNN-MM>` branch (ADR-0002), and a pass
that is killed, launches nothing, or whose work is abandoned leaves its branch behind,
so later passes skip that slice for good. Both real runs left one (the realpass test
repos, and the sandbox until the owner merged). Today only a person deleting the branch
by hand frees the slice, with nothing to say which claims are safe to delete.

## In scope

- `hopper claims`: list the remote's claim branches and what each holds, without
  changing anything.
- `hopper release <NNN-MM>`: delete one claim branch, only when it holds no work.
- A recipe per host that starts `hopper run --once` on a schedule, checked by the owner
  on each host (the release plan's last unmet release-check item).

## Not in scope

- Deleting claims automatically, from `hopper run` or on a timer (see Open questions).
- Deleting a claim that holds commits or has an open pull request, or closing pull
  requests.
- Running as a daemon or keeping state outside git and `.hopper/passes.jsonl`
  (ADR-0001).
- Multi-repo projects (the fast follow in the release plan).

## Depends on

- Nothing new from jig or servo. `hopper claims` reads open pull requests through
  GitHub's REST API, as 001-04 does.

## Settled questions

The owner settled these on 2026-12-22, when approving this spec ("Approve spec 003"):

- hopper never releases a claim on its own. A person releases one with
  `hopper release`; an automatic rule would need a record of claim time, which git does
  not keep.
- `hopper release` leaves this clone's worktree (`.hopper/worktrees/<NNN-MM>`) and its
  local branch in place, as 001-04 does after a pass.

## Slices

- [003-01: List claims](slice-01-claims.md)
- [003-02: Release an empty claim](slice-02-release.md)
- [003-03: Wake recipes, checked on each host](slice-03-wake-recipes.md)
