---
status: ready
---

# 003-02: Release an empty claim

`hopper release <NNN-MM> [--remote origin]` deletes the claim branch `hopper/<NNN-MM>`
on the remote so the slice can be taken again, but only when that loses no work.

## Acceptance Criteria

1. When the claim is `empty` (003-01 AC 2) and has no open pull request, it deletes
   `hopper/<NNN-MM>` on the remote, prints `released hopper/<NNN-MM>` and exits 0.
2. The delete is conditional on the commit it just checked: it pushes with
   `--force-with-lease=refs/heads/hopper/<NNN-MM>:<that commit>`, so a claim that moved
   in between is not deleted. It never uses a plain `--force` or a `+` refspec.
3. A claim with commits beyond the default branch (`work`) is refused: exit 1, the
   commit count is printed, and nothing is deleted.
4. A claim with an open pull request (`pr`) is refused the same way, with its URL.
5. A claim branch that does not exist exits 1 with `hopper: no claim hopper/<NNN-MM>`.
6. An id that isn't `NNN-MM` exits 2 and pushes nothing; an unreachable remote or a
   failing gh exits 2 and deletes nothing.
7. It never deletes any other branch, never touches the default branch, and never
   changes a slice's `status:`. A test with a local bare remote shows only
   `hopper/<NNN-MM>` removed.
8. After a release, `hopper next` offers the slice again when it is `ready`.
9. It leaves this clone's worktree and local branch for the slice in place.
10. Tests use local bare remotes and fake jig and gh commands; nothing contacts GitHub.
