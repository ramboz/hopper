---
name: hopper
description: Run one hopper dispatch pass (choose, claim, launch, record, exit) and set up this host's schedule to wake hopper. Use when the user says "claim this slice", "run a hopper pass", or "wake hopper on a schedule".
---

# hopper: one dispatch pass

hopper takes one ready jig v3 slice per pass: it asks servo whether the slice may run
unattended, claims it with a branch push, launches the command servo prints, records the
outcome, and exits. It never runs the agent loop, judges outcomes, changes a slice's
`status:`, approves or merges anything, or runs as a daemon.

Run the CLI from inside a clone of the target repository:

```sh
python3 "${PLUGIN_ROOT}/bin/hopper" claim <NNN-MM>
```

- Exit 0 prints the claim branch (`hopper/<NNN-MM>`, created on the remote at the tip of
  the default branch).
- Exit 1 prints `CLAIMED hopper/<NNN-MM>`: another pass holds the slice. Do not retry.
- Exit 2 means a bad id or a git or remote failure; nothing was claimed.

`hopper next` and `hopper run --once --host <host>` arrive with slices 001-01 and 001-03.
Until then, a pass is chosen and launched by hand, and only the claim is hopper's.

## Waking hopper on a schedule

On Codex, use an **automation** (a scheduled Codex task). Once `hopper run --once`
ships (slice 001-03), its prompt asks for one pass and its exit code.

A Codex automation may wake hopper, but in v0 a pass cannot launch a Codex worker: servo
refuses `ready launch --host codex` unless `--allow-codex`, which it keeps for attended
runs, and hopper never passes that flag. Have the pass launch on `--host claude` or
`--host copilot` instead.

Keep each scheduled run to one pass: the schedule repeats, hopper does not loop.
