On Claude Code, use a **Routine** (a scheduled session) or, inside a session you keep
open, `/loop <interval> <prompt>`.

- **Working folder:** a clone of the target repository. A Routine runs on its repository's
  checkout; for `/loop`, start Claude Code inside the clone.
- **Environment:** set `HOPPER_JIG` (the jig command, from `jig where`) and
  `HOPPER_SERVO` (servo's `ready.py`) where the session sees them: the Routine's
  environment, or your shell before you start Claude Code. Add `HOPPER_PASS_ENV` if the
  worker needs a token or proxy passed on.
- **Prompt**, with its cap:

  ```
  /loop 30m Run `{{HOPPER}} run --once --host claude --budget-usd 5` once in this folder. Report its exit code and the line it added to .hopper/passes.jsonl, if it added one. Do nothing else.
  ```

  A Routine takes the same prompt without `/loop 30m`, and its schedule sets the interval.

One wake is one pass: the schedule repeats, hopper does not loop. Overlapping wakes are
safe: a second pass that reaches the same slice finds it claimed, and moves on or exits 0.
