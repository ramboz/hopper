On Codex, use an **automation** (a scheduled Codex task).

- **Working folder:** a clone of the target repository; point the automation at it.
- **Environment:** set `HOPPER_JIG` (the jig command, from `jig where`) and
  `HOPPER_SERVO` (servo's `ready.py`) where the automation's runs see them. Add
  `HOPPER_PASS_ENV` if the worker needs a token or proxy passed on.
- **Prompt**, with its cap:

  ```
  Run `{{HOPPER}} run --once --host claude --budget-usd 5` once in this folder. Report its exit code and the line it added to .hopper/passes.jsonl, if it added one. Do nothing else.
  ```

  Use `--host copilot --credits 40` instead to launch on Copilot CLI.

The automation only wakes hopper; the pass launches its worker on `--host claude` or
`--host copilot`. In v0 a pass cannot launch a Codex worker: servo refuses
`ready launch --host codex` without `--allow-codex`, which it keeps for attended runs, and
hopper never passes that flag.

One wake is one pass: the schedule repeats, hopper does not loop. Overlapping wakes are
safe: a second pass that reaches the same slice finds it claimed, and moves on or exits 0.
