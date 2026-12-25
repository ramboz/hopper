---
status: ready
---

# 004-02: One try, from the claim to the draft

`hopper run` does this for one slice, up to criterion 9.

## Acceptance Criteria

1. The worker gets its own clone in a new temporary folder: full files and history of main, a local branch with main's name at the commit the claim
   started from (jig's `fix` skill compares with it), no remote, no credential helper, no hooks. `setup` runs there first, on
   main's code, with a clean environment and before the worker's branch is checked out. If it fails, no worker is started, nothing is spent, and the
   claim is taken back.
2. The worker is started only through `hopper/walls.py`, as `bench/walls` proves it, with the plugin `jig-lean`, `max_usd` and the slice's path. If the
   plugin isn't installed or the sandbox can't start, hopper says so and spends nothing.
3. At `minutes`, the worker and everything it started is stopped, and the try has failed with the reason "ran out of time". Reaching the cap is a
   failed try with "reached its cap of $2.00".
4. hopper never runs anything from the clone. A git hook, `core.fsmonitor`, a filter, an alternate object folder, an `upload-pack` setting or a link in the place
   of a `.git` file that the worker left there does nothing when its commits are taken over.
5. Uncommitted work is not taken over. If the worker committed nothing, the try has failed with "nothing was committed".
6. Before anything is pushed, `servo check --static` judges the commits: secrets in any of them, owner files, decisions, criteria. A change to `.claude/`,
   `.mcp.json`, `.github/`, `servo.json` or `hopper.json` is refused as well, whatever `owner_files` says. If something is refused, nothing leaves the computer, and the try has
   failed with those reasons.
7. Otherwise the branch is pushed without force, and one draft pull request is opened. Its title is `feat: <slice's title> (004-02)`, or `fix: …` when
   the slice's title starts with the word "Fix", which makes servo ask for the proof of a bug fix. The body has the slice, the try, the cost and that no
   person has looked at it.
8. If the worker stopped at a decision (it changed no code and added a proposed decision), the pull request says so in its title and carries the label
   `decision`. It is not tried again, not merged and not reviewed.
9. The clone is removed after its commits are taken over. The log has the start, the end, the cost and the pull request.
10. No line that hopper writes to GitHub holds a path of this computer.
