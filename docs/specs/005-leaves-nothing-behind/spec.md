---
status: ready
---

# Spec 005: hopper leaves nothing behind

## Why

Two known gaps. Both are small, and both are about what hopper leaves on GitHub, where others see it:

- When a slice is stuck, hopper writes the reasons in a comment. Some paths of the owner's computer get through into it, with names of folders in them.
- When a person merges a pull request, or hopper is killed right after a merge, the branch `hopper/<slice>` stays for good.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [Fix: comments show paths of the owner's computer](slice-01-no-paths.md) | — |
| 02 | [The branch of a merged slice goes](slice-02-merged-branches.md) | 01 |

02 needs 01 only because both change `hopper/run.py` and the packages in `hosts/`, and both need room in it: built side by side, they would conflict.

## Not in scope

- Branches of pull requests that were closed without a merge, or that are stuck or stopped. The owner decides about those.
- Paths in what hopper prints and logs on the owner's own computer.
- Names of the owner's computer or account that aren't part of a path.
- The rest of a path in which two words or more follow each other without a `/`, as in `/Users/bob/My Cool Projects/a.py`, if it isn't right after a quote. It looks like a
  sentence, and hiding it would hide sentences.

## Room

`hopper/` has 950 lines without empty ones, and 950 is the limit. So each slice needs a few lines from elsewhere: shorten code that says the same in more
words. No behaviour may change by it, and no test may be weakened, skipped or taken out.

`hosts/` has copies of `hopper/`. After a change, `python3 scripts/build_host_packages.py` writes them again, and the check `packages` compares them.

**Changed after both slices were built:** the limit is 1050 now. 950 made the worker join unrelated lines, which are put back. The coordinator decided that within the plan.
Spec 006 raised it to 1200, spec 007 to 1300, and spec 008 to 1400.

## Decisions it touches

- [ADR-0004](../../decisions/adr-0004-hopper-runs-the-worker-behind-walls.md): a claim is the branch, and deleting it releases the claim. That does no harm once the slice is
  `done` on main, as only a `ready` one is taken. If the owner takes a merge back and the slice is `ready` on main again, the next run builds it again: so it is already after a merge by hopper. hopper still never changes a slice's status and never forces a push over somebody's work.
- [Slice 004-04](../004-unattended-run/slice-04-all-and-status.md): a claim that this computer's log doesn't know is never touched, and `hopper status` changes nothing. Both
  stay. Its note that the branch of a merged slice stays "and does no harm" is replaced by slice 02.

## Chosen without the owner

- In doubt, slice 01 hides too much rather than too little.
- Slice 02 deletes a branch only if GitHub says that its pull request was merged. A slice can be `done` on main because somebody built it another way. Then the branch
  has the only copy of hopper's work, and deleting it would close an open pull request.

This spec was marked `ready` under the owner's line of 2026-12-25 that spec 004 quotes. Merging it is the approval.
