# RUN-003: wake recipes on each host (slice 003-03, AC 4)

AC 4 asks for a person on each host. The owner had Claude run the check instead and
accepted that as the check (owner, 2026-12-23: "Yes it counts"): Claude Code from a cloud
container, Copilot CLI and Codex from a local session on the owner's computer.

## Results

| Host | Host version | hopper | Pass record line (`.hopper/passes.jsonl`) |
|---|---|---|---|
| Claude Code | 2.1.354 | 0.1.1 zip (`--plugin-dir`) | `{"v": 1, "at": "2026-12-22T02:23:17Z", "slice": null, "host": "claude", "outcome": "nothing-ready", "reasons": [], "branch": null, "run_id": null, "command": null, "exit": null, "publish": null, "pr": null}` |
| Copilot CLI | 1.0.128 | 0.1.1 zip, fixed in #11 (0.1.2) | TODO: line from the local session |
| Codex | CLI 0.174.0 | 0.1.1 zip, fixed in #11 (0.1.2) | TODO: line from the local session |

The Claude Code line came from the recipe's `/loop` prompt, copied from the generated
skill with the interval set to 1 minute, in a real interactive session. The test repo
had only done slices, so each wake found nothing ready and launched no worker. Two wakes,
a minute apart, wrote two lines. The second, at 02:24:18Z, matches the first.

## What the check found

1. **v0.1.0, all hosts (B-wake-recipe-plugin-root, 075c9e6, shipped in 0.1.1).** The
   recipe's prompt pasted a shell path, `python3 "${CLAUDE_PLUGIN_ROOT}/bin/hopper" ...`.
   In the scheduled shell the variable was unset, so the run exited 2 with
   `can't open file '/bin/hopper'` and wrote no record. Each recipe now asks the hopper
   skill to run the pass.
2. **v0.1.1, Codex and Copilot CLI (#11, shipped in 0.1.2).** The skill's own command
   failed the same way:
   - Codex never sets `${PLUGIN_ROOT}`.
   - Copilot CLI puts a folder or zip install under `_direct/<generated name>`, which
     the lookup missed.

   Both skills now look the CLI up under the host's plugin folder. With no hopper
   installed, the command exits 2 and runs nothing.

## Known limits (from #11)

- **Copilot CLI, two installs:** with a folder or zip install and a marketplace install,
  the folder or zip copy runs without a warning.
- **Codex, two marketplaces:** the newest version wins only within one marketplace.
- **Codex intervals:** standalone automations run hourly or weekly; shorter intervals
  need one attached to a chat.
- **Not tested:** a pass on Codex against a GitHub remote. The test repo's remote was a
  local folder, and Codex's sandbox had network access off.
