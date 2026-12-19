---
status: Accepted
---

# ADR-0003: hopper pushes a passed run's branch and opens a draft pull request

## Status

Accepted (2026-12-19). The owner chose "Push and open draft" from options A to E, having
been told that it means a pass waits for its worker.

Frame critique by a fresh Opus reviewer (2026-12-19): framing needed changes. It asked for
the waiting choice to be argued, with its alternative and cost; for the risk of publishing
before a person has looked; for the missing retry; and for why a push trigger isn't
enough in Option D. All four are now below. The alternative to waiting was added after the
owner chose.

## Context

Nothing in the factory takes finished work off the machine. The worker commits to the
claim branch in a local worktree and stops; servo judges and jig checks, but neither
pushes. In the first end-to-end run (run 0, 2026-12-19) a person did the push and
opened the draft by hand
([issue 2](https://github.com/ramboz/hopper/issues/2)).

ADR-0001 first said hopper never opens pull requests, in one line with approving and
merging them. The release plan repeated that, yet its ship criteria expect `jig-check`
results "on the resulting pull requests" without saying who opens them.

What constrains the answer:

- CI in a jig repo (`jig-check`) runs on pull requests and checks the branch against the
  pull request's base, so a pushed branch alone gets no CI result.
- servo judges when the worker stops, so nothing the worker does can wait for the
  verdict.
- A worker's exit code 0 doesn't prove a pass: servo also lets a run stop when its own
  check breaks (`env_error`). servo's `ready.py spend status` reports how each run
  ended, by run id.

## Options considered

### Option A: hopper pushes the branch and opens a draft (chosen)

After the worker exits 0 and servo recorded `pass` for that run. hopper is the only
part present before and after the run, it already holds push access for claims, and it
can read servo's result. It also needs a GitHub login that can open pull requests. After
any other run nothing leaves the machine.

### Option B: hopper pushes; a workflow in the target repo opens the draft

Rejected. hopper needs no new credentials, but every target repo must install and
maintain a workflow with pull request write access. CI on a pull request opened with
GitHub's default workflow token waits until someone approves the workflow run; avoiding
that needs another token in each repo.

### Option C: the worker pushes and opens the draft

Rejected. The agent would need push and pull request access, which run 0 denied it on
purpose, and it would publish before servo has judged the work.

### Option D: hopper only pushes; the owner opens the pull request

Rejected. It is the smallest change, but the work gets no CI result until a person acts.
Running `jig-check` on pushes instead would mean changing the workflow in every target
repo, and it would have no pull request base to check against.

### Option E: both steps stay manual in v0

Rejected. Finished work sits on one machine until someone notices, which is the gap
hopper exists to close.

### How hopper learns that the run ended

- **Wait for the command to exit (chosen).** One process sees the launch, the exit code
  and servo's result, so nothing has to be found again later.
- **Launch detached, and let a later pass publish finished runs.** Not chosen for v0. It
  survives hopper being killed, but a pass would then handle other slices than its own,
  needs to find and match earlier runs, and publishes only when the next pass wakes.
  Revisit it if waiting passes get killed in practice.

## Decision

We will have hopper wait for the launched command to exit and, only when it exits 0 and
servo recorded `pass` for that run, push the claim branch with a normal push (never
forced) and open one draft pull request from it to the default branch. If opening the
draft fails, the branch stays pushed and the pass records the failure. If the worktree
has uncommitted changes, nothing is published, because servo may have judged work that
isn't in the commits.

A draft asks for review and approves nothing. hopper still never marks a pull request
ready for review, approves or merges one, or pushes to the default branch. This narrows
the matching line in [ADR-0001](adr-0001-hopper-boundaries.md). Slice
[001-04](../specs/001-dispatch-pass/slice-04-publish.md) specifies the behaviour.

## Consequences

- Easier: a good unattended run ends as a draft with CI results, and the owner's first
  step is the review.
- Harder: hopper now depends on GitHub and its `gh` command for this step. Choosing,
  claiming and pushing still work with any git host.
- Harder: the account running hopper holds a login that can open pull requests, and a
  worker started from the same account may be able to reach it. Keeping the worker away
  from it is the job of servo's launch permissions.
- A pass now lasts as long as its worker. Waiting for an exit code is not supervising:
  hopper does not watch, steer or resume the run. The cost: if hopper is killed while it
  waits, a run that passes is never published, and its claim still blocks the slice.
- Harder: agent commits that no person has seen reach the remote, which may be public, and
  run in that repo's CI, including any change they make to its workflows. In run 0 the
  manual push was also a moment for a person to look.
- There is no retry. The claim stops later passes from taking the slice, so after a failed
  push or draft the work waits for a person.
- Given up: failed and partial work is not visible on the remote. It stays in the local
  worktree, and the claim still blocks the slice until someone releases it.

## Assumptions

- servo keeps reporting each run's end by run id, with `pass` distinct from
  `env_error`, `plateau` and `cap`.
- The host command runs in the foreground and exits when the run ends.
- Target repos limit what CI on a same-repo branch can reach (secrets and token
  permissions), because hopper's drafts run there before review.
- The target repo is on GitHub. On another host the push still works and the draft step
  fails as recorded above.
