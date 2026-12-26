---
status: ready
---

# 006-03: A cancelled check is started again, and `status` says what is missing

## Acceptance Criteria

1. If the job `servo` of a commit ended as `cancelled`, `timed_out`, `startup_failure` or `stale`, hopper asks GitHub once to run it again, says so, and waits for it as for a new one.
2. It does so once for each commit, also over several runs and after a kill. If the job ends without a verdict again, or GitHub refuses, hopper stops waiting and says what to do, as today. `skipped`, `neutral` and `action_required` aren't started again.
3. hopper waits for the new run and doesn't take the old one's end for its answer.
4. `hopper status` says if `servo` or the plugin jig-lean isn't found, in the words that `hopper run` would use, and with `--json` in a field of its own (`missing`, a list). It still changes nothing, shows all else, and exits with 0.
5. hopper looks for jig-lean where `CLAUDE_CONFIG_DIR` points, if it is set, and otherwise in `~/.claude` as today. `HOPPER_JIG` still comes first.
