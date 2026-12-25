On Codex, use an **automation** (a scheduled Codex task). Automations need the ChatGPT
desktop app: the Codex CLI has no scheduling tool.

- **Interval:** a standalone automation runs every hour or more hours, or weekly. A shorter
  interval needs one attached to a chat: open a chat in the working folder and ask Codex to
  schedule the prompt below in that chat, every 30 minutes for example.
- **Working folder:** a clone of the target repository; point the automation at it.
- **Environment:** set `HOPPER_JIG` (the jig command, from `jig where`) and
  `HOPPER_SERVO` (servo's `ready.py`) where the automation's runs see them. The desktop
  app's runs do not get your shell's variables, so set them in the clone's
  `.codex/config.toml`; Codex reads it only when the folder is trusted:

  ```toml
  [shell_environment_policy]
  set = { HOPPER_JIG = "python3 /path/to/jig", HOPPER_SERVO = "/path/to/ready.py" }
  ```

  The paths are this machine's, so keep the file out of commits (for example in
  `.git/info/exclude`). If the worker needs a token or proxy passed on, `HOPPER_PASS_ENV`
  only names the variables: their values must be set there too, which puts a secret in
  that file, so keep it out of commits and readable only by you.
- **Prompt**, with its cap:

  ```
  Use the hopper skill to run one pass in this folder: hopper run --once --host claude --budget-usd 5. Report its exit code and the line it added to .hopper/passes.jsonl, if it added one. Do nothing else.
  ```

  Name the skill, not a path: the skill knows where this host installed hopper, and a
  pasted install path can point at the wrong place or nowhere.

  Use `--host copilot --credits 40` instead to launch on Copilot CLI.

The automation only wakes hopper; the pass launches its worker on `--host claude` or
`--host copilot`. In v0 a pass cannot launch a Codex worker: servo refuses
`ready launch --host codex` without `--allow-codex`, which it keeps for attended runs, and
hopper never passes that flag.

One wake is one pass: the schedule repeats, hopper does not loop. Overlapping wakes are
safe: a second pass that reaches the same slice finds it claimed, and moves on or exits 0.
