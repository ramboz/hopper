---
status: done
---

# 006-03: A cancelled check is started again, and `status` says what is missing

## Acceptance Criteria

1. If the job `servo` of a commit ended as `cancelled`, `timed_out`, `startup_failure` or `stale`, hopper asks GitHub once to run it again, says so, and waits for it as for a new one.
2. It does so once for each commit, also over several runs and after a kill. If the job ends without a verdict again, or GitHub refuses, hopper stops waiting and says what to do, as today. `skipped`, `neutral` and `action_required` aren't started again.
3. hopper waits for the new run and doesn't take the old one's end for its answer.
4. `hopper status` says if `servo` or the plugin jig-lean isn't found, in the words that `hopper run` would use, and with `--json` in a field of its own (`missing`, a list). It still changes nothing, shows all else, and exits with 0.
5. hopper looks for jig-lean where `CLAUDE_CONFIG_DIR` points, if it is set, and otherwise in `~/.claude` as today. `HOPPER_JIG` still comes first.

## Notes

- **How the log says it (2).** The last line of the slice is written once more, with `rerun`: {commit: job}. So it is no new kind of line, the slice stays at its step, and gauge says of it what it
  said before. No change to gauge is needed.
- **Before the request (2).** The line is written before GitHub is asked. A hopper that is killed between the two doesn't ask at all: the next run waits half an hour, and then says that GitHub hasn't
  started the job again.
- **The old run (3)** is told by the id of its job. If GitHub shows no newer one while hopper waits, hopper says so and what to do, and notes job 0 in the log. From then on the old run's end counts, so no
  later run waits half an hour for it. It does the same if GitHub refuses.
- **Found (4)** means that the command is there and can be started, not that it works. `run` now stops with the same words, from the same
  function: before, those for `servo` were the system's, and depended on the folders in `PATH`. `--json` always has `missing`, empty if nothing is.
- **`$HOPPER_SERVO` (4)** can be a path from the current folder. One that can't be read is said like a missing one, and one with only spaces counts as not set.
- **Tried on GitHub, 2026-12-26:** a job that is run again gets a new id. For about a second GitHub shows none at all, and then only the new one.
- **Two tests of `status`** in `tests/test_all.py` hold all that it says. They have the new lines and the new field now.
- **`CLAUDE_CONFIG_DIR` (5)** set to nothing counts as not set. The tests take it out of their environment.
- **A test of 004-03** held that a `cancelled`, `timed_out`, `startup_failure` or `stale` job is not waited for. Its stand-in for GitHub now refuses to run it again. What it asserts is as before.
