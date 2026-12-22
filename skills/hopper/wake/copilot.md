On GitHub Copilot CLI, use `/every <interval> <prompt>` in a session you keep open.

- **Working folder:** a clone of the target repository; start `copilot` inside it.
- **Environment:** export `HOPPER_JIG` (the jig command, from `jig where`) and
  `HOPPER_SERVO` (servo's `ready.py`) in the shell before you start `copilot`. Add
  `HOPPER_PASS_ENV` if the worker needs a token or proxy passed on.
- **Prompt**, with its cap:

  ```
  /every 30m Run `{{HOPPER}} run --once --host copilot --credits 40` once in this folder. Report its exit code and the line it added to .hopper/passes.jsonl, if it added one. Do nothing else.
  ```

One wake is one pass: the schedule repeats, hopper does not loop. Overlapping wakes are
safe: a second pass that reaches the same slice finds it claimed, and moves on or exits 0.
