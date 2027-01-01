---
name: hopper
description: Have the approved slices of this project built with nobody present, show how that stands, or set up this host's schedule to wake hopper. Use when the user says "run hopper", "build the slices while I'm away", "what is hopper doing", or "wake hopper on a schedule".
---

# hopper: build approved slices

hopper takes the first slice that is `ready` on the main branch of the remote, claims it by pushing the branch `hopper/<slice id>`, has
Claude Code, or Copilot CLI, build it in a walled-off clone, and opens a draft pull request. It waits for the check `servo-tests-and-rules`, or `servo` in an older project, and then has servo review it. If one of
them fails, a second worker gets the reasons, and then a stronger model gets two tries if `hopper.json` names one in `escalate`. It merges only if
`hopper.json` on main says so, and never changes the user's checkout.

```sh
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" run    # one slice
```

In place of `run`: `run --all` takes one slice after the other until none can be started. `status` costs nothing and changes nothing: what is claimed,
stopped or stuck and why, what is next, what was spent today, and what is missing on the computer: macOS, the plugin, `servo`, `gh`, or a Claude Code or Copilot CLI that is new enough.


- **It costs money.** Each try may cost up to `max_usd`, a slice has two, and two more with the model and `max_usd` of `escalate` if that is set. Each is reviewed, and all runs of a day on this computer up to `max_usd_per_day`. Start it only when the
  user asks for it, or a schedule that they set up does.
- **The project needs** `hopper.json` and `servo.json` on its main branch. hopper says which one is missing or wrong. Don't write or change
  them unless the user asks. In Claude Code, the skill `setup` does it with them.
- **`local_servers` in `hopper.json`** lets the worker open a port, and so reach all that listens on this computer. Don't turn it on unless the user asks for it.
- **`"worker": "copilot"` in `hopper.json`** has Copilot CLI build in place of Claude Code, on the user's Copilot plan. It needs Copilot CLI 1.0.129 or later, logged in. Don't change it unless the user asks: more is at
  stake, as Copilot's login is one for GitHub. The README of hopper says what differs.
- **The computer needs** macOS, `git`, a `gh` that is logged in, Claude Code 2.1.326 or later with the plugin `jig`, version 3 or later (or `jig-lean`, its older name), and servo: the command `servo`
  in the `PATH`, or else the plugin `servo`, version 1 or later. `$HOPPER_SERVO` names another command for servo, `$HOPPER_GH` one for `gh`, and `$HOPPER_JIG` another folder for the plugin.
- It first looks after pull requests that wait for the user: if none can be merged and one is behind main, it merges main into the first one and pays for a new review.
- If GitHub ends the check without a verdict (cancelled, say), hopper asks it once to run it again, and waits.
- It takes a while: for each try up to `minutes` for the worker, the same again for `setup`, and then the check and the review. Wait for it in the
  background, and don't start the work yourself. If it was stopped, run it again: it goes on where it was.
- It says why each other ready slice is passed over. "nothing to start" is a normal end.
- **Exit code 0:** it did what it could. That can be a pull request that is ready, a slice that is stuck or has to wait, nothing to start, or the day's limit.
  **2:** it couldn't work, and the last line says why.
- Tell the user what it printed. A pull request that is ready has been checked and reviewed by programs, not by a person. Don't merge it.
- A slice keeps its claim. The user can close its pull request and delete the branch `hopper/<slice id>` on the remote to have it tried again.

## Waking hopper on a schedule

Use an **automation** in the ChatGPT desktop app. The Codex CLI can't schedule.

- **Interval:** an automation of its own runs every hour or more hours, or weekly. A shorter one has to be attached to a chat: open a chat in the
  folder, and ask Codex to run the prompt below there every 30 minutes, for example.
- **Folder:** a clone of the project.
- **Environment:** the app's runs don't get your shell's variables. If the project needs `HOPPER_SERVO` or `HOPPER_JIG`, set them in the clone's
  `.codex/config.toml`, which Codex reads only in a folder that is trusted:

  ```toml
  [shell_environment_policy]
  set = { HOPPER_SERVO = "/path/to/servo", HOPPER_JIG = "/path/to/jig" }
  ```

  The paths are those of one computer, so keep the file out of commits.
- **Prompt:**

  ```
  Use the hopper skill to run hopper once in this folder. Report its exit code and what it printed. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where hopper is installed.

The worker is the one that `hopper.json` names, Claude Code or Copilot CLI on this computer, whatever wakes hopper. One wake is one slice, or what was left of an
earlier one. Overlapping wakes are safe: a second run that reaches the same slice finds it claimed, and takes the next.
