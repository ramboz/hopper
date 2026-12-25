# RUN-003: wake recipes on each host (slice 003-03, AC 4)

AC 4 asks for a person on each host. The owner had Claude run the check instead and
accepted that as the check (owner, 2026-12-23: "Yes it counts"; and on the Codex
result: "I accept the desktop-app wake as the Codex evidence for AC 4"): Claude Code from a cloud
container, Copilot CLI and Codex from a session on the owner's Mac.

## Results

| Host | Host version | hopper | Pass record line (`.hopper/passes.jsonl`) |
|---|---|---|---|
| Claude Code | 2.1.354 | 0.1.1 zip (`--plugin-dir`) | `{"v": 1, "at": "2026-12-22T02:23:17Z", "slice": null, "host": "claude", "outcome": "nothing-ready", "reasons": [], "branch": null, "run_id": null, "command": null, "exit": null, "publish": null, "pr": null}` |
| Copilot CLI | 1.0.129 | 0.1.2 zip (`--plugin-dir`) | `{"v": 1, "at": "2026-12-23T04:57:33Z", "slice": null, "host": "copilot", "outcome": "nothing-ready", "reasons": [], "branch": null, "run_id": null, "command": null, "exit": null, "publish": null, "pr": null}` |
| Codex | ChatGPT desktop app 26.908.70816 (engine 0.154.0-alpha.6.2) | 0.1.2 zip (marketplace from the extracted folder) | `{"v": 1, "at": "2026-12-23T16:58:05Z", "slice": null, "host": "claude", "outcome": "nothing-ready", "reasons": [], "branch": null, "run_id": null, "command": null, "exit": null, "publish": null, "pr": null}` |

The Claude Code line came from the recipe's `/loop` prompt, copied from the generated
skill with the interval set to 1 minute, in a real interactive session. The test repo
had only done slices, so each wake found nothing ready and launched no worker. Two wakes,
a minute apart, wrote two lines. The second, at 02:24:18Z, matches the first.

On Copilot CLI, `/every 1m` fired at 04:57:20Z and the pass exited 0. It ran
`<plugin-dir>/bin/hopper`, so the lookup under `installed-plugins` was not exercised.

On Codex, a 1-minute automation attached to a chat fired at 16:57:49Z. The skill's own
lookup found the v0.1.2 CLI. Two more wakes, at 16:59:26Z and 17:00:57Z, were also
`nothing-ready`. Codex's wrapper script failed before printing the exit code (`zsh:
read-only variable: status`, a Codex error, not hopper's), so exit 0 is inferred from
the record. The record says `"host": "claude"` because the Codex recipe launches its pass
on Claude Code. A 05:00:52Z line in the same file is a manual pass, not a wake.

The Mac's jig and servo clones lacked the v3 files, so `HOPPER_JIG` and `HOPPER_SERVO`
pointed at the installed jig-v3 3.0.0-beta.16 and servo-v1 1.0.0-beta.5. No worker was
launched, nothing was pushed, and every schedule was cancelled.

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

3. **v0.1.2, Codex (recipe text).**
   - codex-cli 0.174.0 cannot schedule ("I don't have a scheduling tool available
     here"); automations need the ChatGPT desktop app.
   - The desktop app's runs did not see `HOPPER_JIG` and `HOPPER_SERVO` from the shell.
     Setting them in the repo's `.codex/config.toml`, under
     `[shell_environment_policy] set`, made the wakes work.

   The owner asked for both in the Codex recipe; done with this report's 003-03 commit.

## Known limits (from #11)

- **Copilot CLI, two installs:** with a folder or zip install and a marketplace install,
  the folder or zip copy runs without a warning.
- **Codex, two marketplaces:** the newest version wins only within one marketplace.
- **Codex intervals:** standalone automations run hourly or weekly; shorter intervals
  need one attached to a chat.
- **Not tested:** a pass on Codex against a GitHub remote. The test repo's remote was a
  local folder, and Codex's sandbox had network access off.
