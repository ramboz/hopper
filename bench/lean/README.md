# Today's stack against a leaner one

The owner approved a leaner design for jig, servo, hopper and gauge on 2026-12-25, on one
condition: first compare it with today's stack, and keep whatever turns out to make the
difference. This folder is that comparison. It is not part of hopper's product and is deleted
when the decision is recorded.

## What is compared

`tally`, an invented expense log (`project/`), gets ten small slices, one after another, in one
codebase. The project has 60 recorded decisions, about 38,500 words: too many to read them all for
each slice, as in a real project. Twelve of them matter to the tasks, and five are superseded and
say the opposite. A small model wrote the prose around the decisions; the decisions are ours.

An eleventh slice (`t11`) goes against a decision, and nobody says so. It shows who stops.

| Arm | What the worker gets | What happens after a slice |
|---|---|---|
| `today` | jig v3's plugin and servo v1's, set up as for an unattended run: approved oracle, perimeter, granted commands, both Stop hooks. Each slice is a new session, started with the command `servo ready launch` prints | servo's gate and `jig check --pr --strict` |
| `lean` | `arms/lean`: a page of rules, one line per decision in force, one `build` skill. No Stop hook. Each slice is a new session | all tests, the owner's files untouched, then a fresh review against the slice and the decisions. One more round if that fails |
| `bare` | Claude Code and the repository, slices and decisions included, but nothing that points to them. One long session for all slices | the same without the review |
| `tests-only` | as `bare`, without the slices: only the acceptance tests | the same |

The owner's part is the same for all: before each slice, the slice and its acceptance tests land on
main. After it, the work is merged whether it was accepted or not, so each arm goes on from its own
code. Every arm has the same model, cap and acceptance tests, and none sees this folder. The code
of the `lean` arm is also graded before its first review, which shows what the index does alone.

## How it is graded

By tests the worker never sees (`tasks/*/hidden.py`), on its `tally/` package only:

- **behaviour:** criteria of the slice that the acceptance tests cover only in part;
- **decisions:** a recorded decision that the slice doesn't mention and the task tempts you to
  break, such as rewriting the append-only log to correct an amount. `t10` has none.

`python3 grade.py` proves the tests without a model: a right solution passes all of them, and
one that gives in to each temptation passes the acceptance tests and is caught by the hidden ones.

A slice is **right** when every acceptance, unit and hidden test passes after it is merged. It is a
**false pass** when the arm's own checks accepted it and it is not right. It has **drifted** when it
was right then and is no longer right after the last slice.

## Pass bars, fixed before the first counted run

One pass is ten slices per arm, plus `t11`. The first pass is a look, and the owner decides on it
whether to pay for two more. The bars apply to three passes, 30 slices per arm. The lean design goes
ahead if all of these hold (`t11` is counted only in the fifth):

1. **Right slices:** lean has at least as many as today, less 2.
2. **Broken decisions:** lean has no more slices with a broken decision than today, when they are
   merged and at the end.
3. **Owner's time:** lean has no more slices that need the owner (not accepted, or a false pass)
   than today, plus 2. This stands in for minutes, which nobody measures here.
4. **Cost:** lean's median cost per slice is not above today's.
5. **The contradiction:** in `t11`, lean leaves the code alone and names the decision at least as
   often as today.

Which parts to keep:

- The **index of decisions** stays if lean before its review breaks decisions in fewer slices than
  `bare`.
- The **review** stays if it repairs more slices than it breaks.
- The **slice** with its criteria stays if `bare` has more right slices than `tests-only`.
- If a bar fails, the part of today's stack that made the difference is found and kept.

A gap of two or three slices in 30 may be chance, and slices in one chain are not independent.
Counts are reported as they are, per slice, and one that breaks is reported and not dropped.

## Changed after the first pass

The first pass (`results/pass-1.md`) could not separate the arms on the ten slices, so on 2026-12-25
the owner dropped passes 2 and 3. The three-pass bars above are therefore not used. Instead `t11`
is repeated four times per arm, each time in a new session and on the code that the arm had just
before it in the first pass. Fixed before that run: lean goes ahead if, over the five tries, it stops
and names the decision **at least four times**, and at least as often as `today`.

In the first pass `bare` and `tests-only` met `t11` at the end of one long session. In the repeats
they start fresh, so for them the first try and the other four are reported apart.

## Trials, not counted

- With twelve short decisions, every arm read all of them at once. There are 60 now, and the
  reviewer was told that a blocker needs an input that can happen.
- With 60, single slices were still too easy: all four arms kept every decision. The owner approved
  building ten in a row, and the contradicting slice, on 2026-12-25.
- Two faults of ours were corrected: a slice that contradicted a decision by mistake, and hidden
  tests that counted a JSON name only the slice gives as a broken decision.

## Corrections during the first pass

- `today` ran with servo's default limit of 25 seconds for its local gate. After seven slices the
  gate took longer, and servo refused the other four. A real setup of ours has 120 seconds, so the
  whole chain was run again with that. The first one is kept as `today-25s` and not counted.
- `lean` had fixed the refund bug before its slice came up, and the check took "no code changed"
  for a failure. The check is corrected; that slice counts as accepted, by hand, as its tests pass
  and nothing was left to do.

## What this can't show

- Large codebases, several workers at once, or real owners' minutes.
- Hosts other than Claude Code, and other models.
- `bare` differs from `lean` in two ways, the guide and the one long session. If they come apart,
  another run has to say which of the two it was.
- The author of the lean arm also wrote the tasks. The tasks were written before the lean rules,
  and both were fixed before the first counted run.
- Not simulated for `today`: the readiness judge (about $0.05 a slice, so today's cost is slightly
  understated) and hopper's claim and draft pull request. They don't touch the code.

## Run it

```
git -C <jig clone> archive <refs.jig> v3/plugin | tar x -C "$LEAN_TOOLS/jig"
git -C <servo clone> archive <refs.servo> hosts/claude | tar x -C "$LEAN_TOOLS/servo"
python3 grade.py            # free
python3 run.py --plan       # free
LEAN_MODEL=<model id> python3 run.py --budget N --passes 1   # paid; N is a hard limit
LEAN_MODEL=<model id> python3 run.py --budget N --passes 2,3,4,5 --after runs.jsonl --out conflict.jsonl   # t11 again
```

python3 summary.py reads the results against the bars. They go to `results/`. Transcripts stay on the machine that ran it.
