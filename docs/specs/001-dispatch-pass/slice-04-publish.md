---
status: done
---

# 001-04: Publish a passed run as a draft pull request

After a good run, `hopper run --once` pushes the claim branch and opens a draft pull
request, so finished work reaches the owner without a manual step
([ADR-0003](../../decisions/adr-0003-publish-passed-runs-as-drafts.md)).

Builds on 001-03, which is done, and changes two things in it:

- It replaces one clause of AC 6, "never opens [...] a pull request"; the rest of that
  criterion still holds (AC 9 below).
- AC 5 gives each pass one record line. A pass that launches now also writes a `started`
  line first (AC 13 below; owner, 2026-12-19).

## Acceptance Criteria

1. `hopper run --once` waits for the launched command to exit before it publishes or
   records anything about the result.
2. It publishes only when the command exited 0 and `ready.py spend status` reports
   `end` as `pass` for this pass's run id. In every other case it pushes nothing and
   opens nothing. Tests cover exit 0 with `env_error`, `plateau`, `cap` and no recorded
   end, a non-zero exit with `pass`, a `pass` that belongs to another run id, and a
   `spend status` that fails or can't be parsed.
3. Even after a pass, it publishes nothing when the worktree has uncommitted or
   untracked files (ignored files don't count), when its HEAD is not the claim branch,
   or when the branch has no commit beyond the claimed one.
4. It pushes only `hopper/<NNN-MM>`, with a normal push and never a force option. If the
   remote branch is gone or no longer at the claimed commit, it pushes nothing.
5. After the push it opens exactly one draft pull request, from the claim branch to the
   remote's default branch, through GitHub's REST API (`gh api .../pulls` with
   `draft=true`; owner, 2026-12-22). The title is the subject of the
   branch's first commit after the claimed one. The body names the slice id and run id,
   and says the work was built unattended, that servo recorded a pass, and that no
   person has reviewed it yet. The body contains no local path.
6. If the branch already has an open pull request, it opens no second one and records
   the existing one's URL.
7. If the push fails, no draft is attempted. If the draft fails (`gh` missing, not
   logged in, or refused), the branch stays pushed. Both cases record the error, print
   it and exit 2. Publishing nothing under ACs 2 to 4 exits 0.
8. Whatever the result, hopper leaves the worktree and its commits in place and does not
   release the claim.
9. It never pushes to the default branch, marks a pull request ready for review, turns
   on auto-merge, approves, merges, or changes a slice's `status:`. A test with a local
   bare remote shows that a published pass changed only `hopper/<NNN-MM>`.
10. The pass record gains two fields. `publish` is null when nothing was launched and on
    the `started` line (AC 13). On the `launched` line it is one of `draft-opened`,
    `draft-exists`, `draft-failed`, `push-failed`, `not-passed` (AC 2), `unclean` (AC 3),
    `no-commits` (AC 3) or `claim-moved` (AC 4). On a `launch-failed` line it is null.
    `pr` is the pull request's URL or null. `reasons` carries the detail, and the fields
    from 001-03 keep their meaning.
11. hopper uses the login `git` and `gh` already have. It asks for no token, and writes
    none to the pass record or its output.
12. Tests use fake `servo`, host and `gh` commands on `PATH`; nothing contacts GitHub.
13. After the claim and just before the launched command runs, hopper appends a record line
    with `outcome` `started`, the run id, branch and command, and `exit` null. The line
    written when the pass ends (`launched` or `launch-failed`) has the same run id, and the
    two count as one pass. A test kills a pass while its command runs and finds its
    `started` line and no later line for that run id. A pass that never gets that far still
    writes one line.

## Depends on

- gauge reads the pass record. It must accept `publish` and `pr`, and count a `started`
  line and the later line with its run id as one pass (owner, 2026-12-19: do it).
- AC 3 counts untracked files, so git must ignore everything servo writes in the worktree,
  or no run would ever publish (owner, 2026-12-19: do it). servo issue 99 covers one such
  folder, `.servo/ready/`; the Stop hook and gate also write `.servo/runs/` and
  `.servo/gate-runs/`.

Settled: a pass killed while it waits leaves its `started` line (AC 13; owner,
2026-12-19). Its run is not published.
