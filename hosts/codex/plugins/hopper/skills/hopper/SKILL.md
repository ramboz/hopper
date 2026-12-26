---
name: hopper
description: Have the next approved slice of this project built with nobody present, or set up this host's schedule to wake hopper. Use when the user says "run hopper", "build the next slice while I'm away", or "wake hopper on a schedule".
---

# hopper: build the next slice

hopper takes the first slice that is `ready` on the main branch of the remote, claims it by pushing the branch `hopper/<slice id>`, has
Claude Code build it in a walled-off clone, and opens a draft pull request. It never merges, and never changes the user's checkout.

```sh
python3 "$(find -L "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -maxdepth 5 -path "*/bin/hopper" | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)" run    # one slice, one try, then exit
```

- **It costs money.** Each run may cost up to `max_usd`, and all runs of a day on this computer up to `max_usd_per_day`. Start it only when the
  user asks for it, or a schedule that they set up does.
- **The project needs** `hopper.json` and `servo.json` on its main branch. hopper says which one is missing or wrong. Don't write or change
  them unless the user asks.
- **The computer needs** `git`, a `gh` that is logged in, Claude Code with the plugin `jig-lean`, and the `servo` command. `$HOPPER_SERVO` names
  another command for servo, and `$HOPPER_JIG` another folder for the plugin.
- It takes a while: up to `minutes` for the worker, and the same again for `setup`. Wait for it, and don't start the work yourself.
- It says why each other ready slice is passed over. "nothing to start" is a normal end.
- **Exit code 0:** it did what it could. That can be a draft, a try that failed, nothing to start, or the day's limit. **2:** it couldn't work, and the last line says why.
- Tell the user what it printed. A draft has not been looked at by anyone: don't call it finished, and don't merge it.
- What happened and what it cost is in `hopper/log.jsonl` in the project's `.git` folder. A failed try keeps its claim, and the user can
  delete the branch `hopper/<slice id>` on the remote to have the slice taken again.

## Waking hopper on a schedule

Use an **automation** in the ChatGPT desktop app. The Codex CLI can't schedule.

- **Interval:** an automation of its own runs every hour or more hours, or weekly. A shorter one has to be attached to a chat: open a chat in the
  folder, and ask Codex to run the prompt below there every 30 minutes, for example.
- **Folder:** a clone of the project.
- **Environment:** the app's runs don't get your shell's variables. If the project needs `HOPPER_SERVO` or `HOPPER_JIG`, set them in the clone's
  `.codex/config.toml`, which Codex reads only in a folder that is trusted:

  ```toml
  [shell_environment_policy]
  set = { HOPPER_SERVO = "/path/to/servo", HOPPER_JIG = "/path/to/jig-lean" }
  ```

  The paths are those of one computer, so keep the file out of commits.
- **Prompt:**

  ```
  Use the hopper skill to run hopper once in this folder. Report its exit code and what it printed. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where hopper is installed.

The worker is always Claude Code on this computer, whatever wakes hopper. One wake is one slice. Overlapping wakes are safe: a second run
that reaches the same slice finds it claimed, and takes the next.
