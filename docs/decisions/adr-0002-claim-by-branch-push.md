---
status: Proposed
---

# ADR-0002: Claim a slice by creating its branch with a create-only push

## Status

Proposed (2026-12-17). The owner suggested a branch push as the claim.

## Context

Two workers on the same slice duplicate work. jig v3 dropped claims and reservations
(jig's old ADR-0076) as an accepted risk, to revisit if duplicate work recurs. Once hopper
launches more than one run, duplicate work becomes likely rather than occasional. The
claim has to be atomic, made before any work starts, and work with plain git.

## Options considered

### Option A: create-only branch push (chosen)

`git push origin <sha>:refs/heads/hopper/<NNN-MM> --force-with-lease=refs/heads/hopper/<NNN-MM>:`.
An empty expected value means the ref must not exist yet, and the server checks that
atomically. The claim exists before any work, works on any git host, shows up in every
branch list, and the claim branch becomes the worker's branch.

### Option B: an open draft pull request as the claim

Rejected. It needs the forge's API, exists only once a pull request is opened (after
work has started), and ties hopper to GitHub. A pull request can still be opened later
so people can see the work.

### Option C: a hidden ref such as `refs/claims/<N>` (jig v2's approach)

Rejected. Hidden refs don't show in the forge's interface, need their own cleanup, and
jig v3 deliberately dropped them.

### Option D: no claims

Rejected. With more than one worker, duplicate work is a matter of time.

## Decision

We will claim a slice by creating the branch `hopper/<NNN-MM>` with a create-only push.
The worker's commits go on that branch. Deleting the branch releases the claim.

## Consequences

- Easier: one git command; anyone can see and release a claim without hopper.
- Harder: claims left behind by crashed or abandoned runs block their slices until
  removed, so a staleness rule is needed (deferred in the release plan).
- The branch name ties claims to jig slice ids (`NNN-MM`).
- git skips the lease check when the ref already holds the pushed SHA and reports the
  push as up to date (`=`, exit 0), so a second claim at the same default-branch tip
  would look like a win; hopper treats `=` as `CLAIMED`, and on a rejection (`!`)
  re-reads the ref with `ls-remote` to tell a claim from any other refusal.

## Assumptions

- The remote applies `--force-with-lease` with an empty expected value atomically, as
  the git protocol specifies.
- Branch protection doesn't block creating `hopper/*` branches.
