---
status: ready
---

# 003-03: Wake recipes, checked on each host

hopper's skill gives each host a recipe that starts `hopper run --once` on a schedule.
This slice needs a person on each host; it stays `ready` until the owner has checked it,
then is recorded with no code change beyond the recipes' text.

## Acceptance Criteria

1. Each host's skill (`skills/hopper/wake/<host>.md`) gives a recipe to copy: the
   schedule command (Claude Code Routines or `/loop`, Copilot CLI `/every`, Codex
   automation), the working folder (a clone of the target repo), the environment
   (`HOPPER_JIG`, `HOPPER_SERVO`), and the exact `hopper run --once` command with its cap.
2. Each recipe says one pass per wake, and that overlapping wakes are safe because a
   second pass finds the slice claimed.
3. The Codex recipe wakes hopper from a Codex automation and launches the pass on
   `--host claude` or `--host copilot`, since a v0 pass never launches a Codex worker.
4. On each of Claude Code, Copilot CLI and Codex, the owner installs hopper from its
   release zip or marketplace, sets up that host's recipe on a test repo, and sees it
   start at least one pass that writes a line to `.hopper/passes.jsonl`. The owner
   records each result (host, version, pass record line) in a run report.
