---
status: done
---

# 001-03: Check, claim, launch and record one pass

`hopper run --once --host claude|copilot|codex [--budget-usd X | --credits N]` runs a
full pass for one slice, on the named host in a local worktree, then exits.

servo's `ready.py` is the command in `$HOPPER_SERVO` (default `ready.py` on `PATH`). A
person runs `ready.py check` and `ready.py approve` for a slice beforehand; hopper never
runs either (owner, 2026-12-19: launch only).

## Acceptance Criteria

1. It takes ready, unclaimed slices in 001-01's order and, for each, asks
   `ready.py launch --target <clone> --goal <NNN-MM> --host <host>` with the cap flags it
   was given, until one prints a launch command. It never runs `ready.py check` or
   `ready.py approve`.
2. When `ready.py launch` refuses a slice (for example `unapproved_ready`, or the spend
   ceiling is reached), nothing is claimed or launched for it and the pass tries the next
   ready, unclaimed slice (owner, 2026-12-19). If none gives a command, the pass records
   every refusal with its reasons and exits 0.
3. Only after servo gives a launch command does it claim the slice (001-02). If the
   claim fails because another pass holds it, nothing is launched and the pass is
   recorded as `claimed-elsewhere`.
4. It runs exactly the command servo printed, as-is, in a new git worktree on the claim
   branch. hopper adds, removes and changes nothing in it, including the
   `env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=<id>` prefix servo prints (AC 12).
5. Each pass appends one JSON line to `.hopper/passes.jsonl` with the time, slice id,
   outcome and reasons, claim branch (or none), the command launched (or none), and its
   exit code when known.
6. It never pushes to the default branch, never opens, approves or merges a pull
   request, and never changes a slice's `status:`. A test with a local bare remote shows
   the default branch unchanged after a pass.
7. It launches at most one slice per invocation, then exits.
8. `--host` (`claude`, `copilot` or `codex`) and the cap flags (`--budget-usd`,
   `--credits`) are passed through unchanged to `ready.py launch` (owner, 2026-12-19:
   pass-through flags); any other host exits 2 before servo is called. hopper never
   passes `--allow-codex`.
9. When servo refuses `--host codex` (servo v1 refuses it without `--allow-codex`),
   hopper prints servo's refusal as-is, records it, pushes no claim, launches nothing,
   tries no further slice and exits 2. Unlike the refusals in AC 2, this one recurs on
   every slice and every pass until the configuration changes. (A known v0 limit: no
   Codex worker.)
10. Tests use fake `servo` and host commands on `PATH`; no real host CLI runs in CI.
11. When servo has printed a launch command but the pass does not run it (for example,
    the claim is held elsewhere or the claim push fails), hopper releases the spend
    servo reserved for that run with `ready.py spend record --run <run id> --usd 0`
    (`--credits 0` for a Copilot run), and `ready.py spend status` then no longer counts
    the run at its full cap.
12. hopper runs servo's printed command with its
    `env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=<id>` prefix intact. It never makes up,
    sets or changes `PEGBOARD_RUN_ID`; it reads the run id from that prefix.
13. The pass record (AC 5) includes that run id, the one servo's spend ledger records
    for the launch, so passes, servo runs and host transcripts can be joined on it.

## Proposed pass record (for the owner to settle)

Proposed by gauge, which reads the record, and adjusted to hopper's outcomes. One JSON
object per line in `.hopper/passes.jsonl` (AC 5, AC 13):

```json
{"v": 1, "at": "<UTC ISO 8601>", "slice": "NNN-MM" | null, "host": "claude|copilot|codex",
 "outcome": "launched|launch-refused|claimed-elsewhere|claim-failed|launch-failed|nothing-ready",
 "reasons": ["…"], "branch": "hopper/NNN-MM" | null,
 "run_id": "<PEGBOARD_RUN_ID>" | null, "command": "…" | null, "exit": 0 | null}
```

- `outcome` is what the pass did: `launched` (AC 4), `launch-refused` (servo refused
  every ready slice, or refused Codex, AC 2 and AC 9), `claimed-elsewhere` (AC 3),
  `claim-failed` (the claim push failed for another reason), `launch-failed` (the
  claim was made but the worktree or the command could not start; the claim branch
  stays; kept by the owner on 2026-12-19) and `nothing-ready` (no ready, unclaimed
  slice).
- `slice` is the slice launched or claimed, or the one Codex was refused for; null
  when servo refused every slice (each refusal is in `reasons`) or nothing was ready.
- `reasons` holds servo's refusals as `<NNN-MM>: <refusal>`, or the claim error.
- `exit` is the launched command's exit code (the pass waits for it), otherwise null.

Changed from gauge's proposal: gauge's single `verdict` field mixed servo's verdict with
hopper's own results. hopper no longer runs `ready check` (owner, 2026-12-19), so there
is no servo verdict to record: `verdict` is dropped and `outcome` holds hopper's result,
adding `launched`, `claim-failed`, `launch-failed` and `nothing-ready`. `slice` may be null. The other
fields are unchanged.
