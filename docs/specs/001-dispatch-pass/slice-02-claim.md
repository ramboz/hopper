---
status: draft
---

# 001-02: Claim a slice with a branch push

`hopper claim <NNN-MM>` takes a slice for one worker, atomically, using only git
(ADR-0002).

## Acceptance Criteria

1. When no claim branch exists, it creates `hopper/<NNN-MM>` on the remote at the tip of
   the default branch, prints the branch name and exits 0.
2. When the branch already exists, it exits 1 with `CLAIMED`, and the remote branch is
   unchanged.
3. Two claims for the same slice started at the same time against one remote: exactly
   one exits 0 (tested against a local bare repository).
4. The push is create-only (`--force-with-lease=<ref>:` with an empty expected value);
   hopper never uses a plain `--force`.
5. An id that isn't of the form `NNN-MM` exits 2 and pushes nothing.
6. If the remote can't be reached, it exits 2 and reports no claim.
