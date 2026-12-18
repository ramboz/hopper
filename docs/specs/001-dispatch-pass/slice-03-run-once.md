---
status: ready
---

# 001-03: Check, claim, launch and record one pass

`hopper run --once --host claude|copilot|codex` runs a full pass for one slice, on the
named host in a local worktree, then exits.

## Acceptance Criteria

1. It chooses a slice (001-01) and runs `servo ready check` on it. Only if the verdict
   is `ready` and approved does it ask `servo ready launch` for the launch command.
2. If servo's verdict is anything else, or `servo ready launch` refuses (for example
   because the spend ceiling is reached), nothing is claimed or launched; the verdict
   or refusal and its reasons are recorded, and it exits 0.
3. Only after servo gives a launch command does it claim the slice (001-02). If the
   claim fails because another pass holds it, nothing is launched and the pass is
   recorded as `claimed-elsewhere`.
4. It runs exactly the command servo printed, as-is, in a new git worktree on the claim
   branch. hopper adds, removes and changes nothing in it, including the
   `env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=<id>` prefix servo prints (AC 12).
5. Each pass appends one JSON line to `.hopper/passes.jsonl` with the time, slice id,
   servo verdict, claim branch (or none), the command launched (or none), and its exit
   code when known.
6. It never pushes to the default branch, never opens, approves or merges a pull
   request, and never changes a slice's `status:`. A test with a local bare remote shows
   the default branch unchanged after a pass.
7. It handles at most one slice per invocation, then exits.
8. `--host` (`claude`, `copilot` or `codex`) is passed through unchanged to
   `servo ready launch --host`; any other value exits 2 before servo is called. hopper
   never passes `--allow-codex`.
9. When servo refuses `--host codex` (servo v1 refuses it without `--allow-codex`),
   hopper prints servo's refusal as-is, records it, pushes no claim, launches nothing
   and exits 2. Unlike the refusals in AC 2, which exit 0, this one recurs on every pass
   until the configuration changes. (A known v0 limit: no Codex worker.)
10. Tests use fake `servo` and host commands on `PATH`; no real host CLI runs in CI.
11. When servo has printed a launch command but the pass does not run it (for example,
    the claim is held elsewhere or the claim push fails), hopper releases the spend
    servo reserved for that run with `ready.py spend record --run <run id> --usd 0`, and
    `ready.py spend status` then no longer counts the run at its full cap.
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
 "outcome": "launched|not-ready|launch-refused|claimed-elsewhere|claim-failed|nothing-ready",
 "verdict": "ready|needs_tightening|unsafe_for_autonomy" | null, "reasons": ["…"],
 "branch": "hopper/NNN-MM" | null, "run_id": "<PEGBOARD_RUN_ID>" | null,
 "command": "…" | null, "exit": 0 | null}
```

- `outcome` is what the pass did: `launched` (AC 4), `not-ready` (servo's verdict was
  not an approved `ready`, AC 2), `launch-refused` (`servo ready launch` refused,
  including the Codex refusal, AC 2 and AC 9), `claimed-elsewhere` (AC 3),
  `claim-failed` (the claim push failed for another reason) and `nothing-ready` (no
  slice to take; `slice` is null).
- `verdict` is only servo's `ready check` verdict, or null when servo was not asked.
- `reasons` holds servo's reasons, or servo's refusal, or the claim error.
- `exit` is the launched command's exit code when known (AC 5), otherwise null.

Changed from gauge's proposal: gauge's single `verdict` field mixed servo's verdict with
hopper's own results (`refused`, `claimed-elsewhere`). They are split into `verdict`
(servo's only) and a new `outcome` (hopper's), and `outcome` adds `launched`,
`claim-failed` and `nothing-ready`, which gauge's list did not name. `slice` may be null
for a `nothing-ready` pass. The other fields are unchanged.
