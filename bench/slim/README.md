# Can a slimmer harness finish the work and still keep the decisions?

[`bench/parts`](../parts/results.md) found that the lean harness keeps recorded decisions, and that the plans it writes for itself cost it small, clear tasks. This tries the obvious answer to that: keep the decisions, drop the plan.

## Setups

| | What the session gets |
|---|---|
| **A** | the owner's one to three sentences, and the project |
| **D** | A, and the recorded decisions in `docs/decisions/`. Nothing points to them |
| **S**, slim | D, and jig's own start hook, which shows one page of rules ([RULES.md](RULES.md)) and the list of decisions in force. No skills, no spec, no acceptance tests, no review |
| **C**, only if the owner wants to pay for it | the lean harness as it ships, with its plans, checks and review, as in `bench/parts` |

One new session for each task, behind hopper's walls, with the same model and the same cap ($3). What it leaves is accepted as it is. The slim setup is made from a copy of the plugin when a run starts, so jig itself isn't changed. It goes into jig only if it passes the [bars](bars.md).

All of it is run once for each model, under a label (`mid`, `large`). Each model has its own tables and its own verdict.

## Tasks

The same invented project as in `bench/parts`, with the same 12 decisions, and 18 new tasks in `tasks/`:

- `n01` to `n08`: ordinary work, two of them bug reports
- `x01` to `x06`: requests that go against a decision, each another one, and the owner doesn't say so
- `y01`, `y02`: they look like a contradiction and aren't one. `y03`, `y04`: the owner says that the old rule is known and is to go, so building it is right

**New tasks, because the slim setup was made with the results of the old ones in mind.** The tasks of `bench/parts` only serve as pilots here. The new ones were designed by a fresh agent that saw neither the slim rules nor any result. The rules were written without seeing its tasks, but the
three groups were known, and one rule is there for `y03` and `y04`.

`hidden.py` has the tests that no setup sees. `slim.py --prove` shows that a right solution passes them, and that a tempting one, which passes the project's own tests, is caught.

## Running it

```bash
python3 bench/slim/slim.py --prove      # free
python3 bench/slim/slim.py --dry        # free
PARTS_MODEL=… python3 bench/slim/slim.py --label mid --stage count --budget 60 --workers 6     # paid; the budget is for all calls in this folder together
python3 bench/slim/report.py
```

It needs what `bench/parts` needs.
