On Codex, use an **automation** (a scheduled Codex task). Its prompt asks for one
pass and its exit code, for example `hopper run --once --host claude --budget-usd 5`.

A Codex automation may wake hopper, but in v0 a pass cannot launch a Codex worker: servo
refuses `ready launch --host codex` unless `--allow-codex`, which it keeps for attended
runs, and hopper never passes that flag. Have the pass launch on `--host claude` or
`--host copilot` instead.
