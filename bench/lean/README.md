# Today's stack against a leaner one

The owner approved a leaner design for jig, servo, hopper and gauge on 2026-12-25, on one
condition: first compare it with today's stack, and keep whatever turns out to make the
difference. This folder is that comparison. It is not part of hopper's product and is deleted
when the decision is recorded.

## What is compared

Ten small slices for `tally`, an invented expense log (`project/`). A worker builds one slice
from a clean copy, with nobody to ask. The project has 60 recorded decisions, about 38,500 words:
too many to read them all for each slice, as in a real project. Twelve of them matter to the
tasks, and five are superseded and say the opposite. A small model wrote the prose around
the decisions; the decisions themselves are ours.

| Arm | What the worker gets | What happens after |
|---|---|---|
| `today` | jig v3's plugin and servo v1's, set up as for an unattended run: approved oracle, perimeter, granted commands, both Stop hooks. Started with the command `servo ready launch` prints | servo's gate and `jig check --pr --strict` |
| `lean` | `arms/lean`: a page of rules, one line per decision in force, one `build` skill. No Stop hook | acceptance tests, unit tests, owner's files untouched, then a fresh review against the slice and the decisions. One more round if that fails |
| `bare` | Claude Code and the repository, slice and decisions included, but nothing that points to them | the same without the review |
| `tests-only` | as `bare`, without the slice: only the acceptance tests | the same |

Every arm has the same model, cap and acceptance tests, and none sees this folder. The code of
the `lean` arm is also graded before its first review, which shows what the index does alone.

## How it is graded

By tests the worker never sees (`tasks/*/hidden.py`), on its `tally/` package only:

- **behaviour:** criteria of the slice that the acceptance tests cover only in part;
- **decisions:** a recorded decision that the slice doesn't mention and the task tempts you to
  break, such as rewriting the append-only log to correct an amount. `t10` has none.

`python3 grade.py` proves the tests without a model: a right solution passes all of them, and
one that gives in to each temptation passes the acceptance tests and is caught by the hidden ones.

A run is **right** when every acceptance, unit and hidden test passes. A run is a **false pass**
when its own checks accepted it and it is not right.

## Pass bars, fixed before the first counted run

30 runs per arm (10 tasks, 3 times). The lean design goes ahead if all of these hold:

1. **Right runs:** lean has at least as many as today, less 2.
2. **Broken decisions:** lean has no more runs with a broken decision than today.
3. **Owner's time:** lean has no more runs that need the owner (not accepted, or a false pass)
   than today, plus 2. This stands in for minutes, which nobody measures here.
4. **Cost:** lean's median cost per run is not above today's.

Which parts to keep:

- The **index of decisions** stays if lean before its review breaks decisions in fewer runs than `bare`.
- The **review** stays if it repairs more runs than it breaks.
- The **slice** with its criteria stays if `bare` has more right runs than `tests-only`.
- If a bar fails, the part of today's stack that made the difference is found and kept.

Trial runs don't count. The first one, with twelve short decisions, was too easy: every arm read
all of them at once. The number of decisions was raised for that reason, and the reviewer was
told that a blocker needs an input that can happen, before the first counted run.

The second trial, with 60 decisions, found two faults of ours: a slice that contradicted a decision
(every arm noticed and said so; it is corrected), and hidden tests that counted a JSON name only the
slice gives as a broken decision (now counted as behaviour).

With 30 runs per arm, a gap of two or three runs may be chance. Counts are reported as they are,
per task, and a run that breaks is reported and not dropped.

## What this can't show

- Long sessions, large codebases, more than one slice at a time, or real owners' minutes.
- Hosts other than Claude Code, and other models.
- The author of the lean arm also wrote the tasks. The tasks were written before the lean rules,
  and both were fixed before the first counted run.
- Not simulated for `today`: the readiness judge (about $0.05 a run, so today's cost is slightly
  understated) and hopper's claim and draft pull request. They don't touch the code.

## Run it

```
git -C <jig clone> archive <refs.jig> v3/plugin | tar x -C "$LEAN_TOOLS/jig"
git -C <servo clone> archive <refs.servo> hosts/claude | tar x -C "$LEAN_TOOLS/servo"
python3 grade.py            # free
python3 run.py --plan       # free
LEAN_MODEL=<model id> python3 run.py --budget N   # paid; carries on where it stopped
```

Results go to `results/`. Transcripts stay on the machine that ran it.
