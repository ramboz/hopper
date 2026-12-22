---
status: ready
---

# 003-01: List claims

`hopper claims [--remote origin]` lists every `hopper/<NNN-MM>` branch on the remote and
what it holds, and changes nothing.

## Acceptance Criteria

1. It prints one line per claim branch on the remote, sorted by slice id, with the slice
   id, the branch's commit, and its state; with no claim branch it prints
   `hopper: no claims` and exits 0.
2. A claim whose commit is in the default branch's history (no work beyond what it was
   claimed at) is `empty`.
3. A claim with commits that are not in the default branch is `work`, with the number of
   those commits.
4. A claim with an open pull request from its branch is `pr` with the pull request's
   URL, whatever its commits, looked up through GitHub's REST API with the login `gh`
   already has.
5. Each line also names the slice's status from `jig status --json`, or `unknown slice`
   when jig does not list it.
6. If the remote can't be reached, or jig or gh fails, it exits 2 naming the cause and
   prints no claim list.
7. It creates, deletes or changes no branch, file or commit, locally or on the remote,
   and fetches nothing into local refs.
8. Tests use local bare remotes and fake jig and gh commands; nothing contacts GitHub.
