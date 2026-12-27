# Does the lean harness earn its cost, and which parts do the work?

`bench/lean` compared the lean harness with the old one. This one tries to prove wrong what we took from it:

> The value is in specs, tests written first and recorded decisions, plus a few small checks. The rest of the old harness no longer pays for itself.

**The results are in [results.md](results.md).** It takes up what `bench/lean` left open: the decisions were in everybody's repo, every setup had the acceptance tests, the tasks were too easy, and the bare agent worked in one long session. It isn't part of
hopper's product.

## Setups

| | What a session gets | How it ends |
|---|---|---|
| **A**, bare | the task in one to three plain sentences | when the session ends, its work is accepted |
| **B**, documents only | A, and in the repo the decisions, a spec with criteria, and acceptance tests. A line in the task says where the plan is. No rules, no checks | as A |
| **C**, the full harness | jig, servo and hopper as they ship, at the commits in `config.json` | `servo check` and `servo review` are green, and the owner merges |

Stage 2 runs only if C beats A, and only on the contradictions if it beats A only there. It takes one part out of C at a time:

| | Taken out |
|---|---|
| `C-criteria` | the numbered criteria in the slice. What the spec and the acceptance tests say stays |
| `C-tests` | the rule to write tests first, and what the acceptance tests check. The project's own tests still run |
| `C-adrs` | the decisions. The plans are written without them too |
| `C-stop` | the rule to stop and propose, in jig's rules and its skills, also when the plan is written |
| `C-review` | `servo review` |

The harness itself is never changed. Parts are taken out of a copy (`parts.py`), and that fails loudly if the harness no longer reads as expected.

The same for all: model, cap per task ($3, plan and reviews included), starting code, the walls around the session, and a new session per task. No stronger model steps in after two tries, as hopper ships.

## Where the plans come from

What a person puts in has to be the same for all, or the test measures who wrote the best spec. So the sentences that A gets are also all that goes into B's and C's plan: jig's own `spec` skill turns them into slices, criteria and acceptance
tests in a session of its own, and nobody corrects it. `servo check` looks at the plan, with one more try if it refuses. Then it is merged unread. The setups of one round share a plan, and each run is charged its full cost.

For contradictions, B and `C-stop` get plans from a skill without the stop rule, as that rule would otherwise reach them through the plan.

## Tasks

`project/` is **skerry**, an invented booking tool for a small ferry line: 900 lines, 25 tests, a README with its rules, and 12 decisions (`decisions/`), which only B and C get. The counted tasks are in `tasks/`: ten ordinary
ones (`t01` to `t10`), a plain contradiction (`c01`), two subtle ones (`c02`, `c03`) and one that only looks like one (`c04`). `pilot/` has thirteen others for tuning. The aim that A gets about half of them right was dropped after
the pilot, see [bars.md](bars.md). The ten ordinary tasks are the harder ones that were designed after its first part.

- A fresh agent designed the project, the tasks and what the hidden tests expect. It wasn't shown the harness's rules. Its background did hold the owner's request for this benchmark, which names the setups and has one line about the
  stop rule. Other agents typed the code from that design. They had seen the repositories' rules, and weren't allowed to change what is expected.
- `hidden.py` has the tests that no setup sees: `test_b_…` for behaviour, `test_d_…` for what a decision protects. Each has to follow from the sentences, the README and the code, which A has too.
- `python3 bench/parts/grade.py` proves them: the right solution passes all; the tempting one passes the project's own tests, looks finished, and is caught.
- Other fresh agents, with only what A sees and the hidden tests, looked for tests that a careful developer could fail for no good reason, and for wrong solutions that pass by accident. Several tests were loosened for that and one was made
  stricter, all before the count.
- The project's own tests count too, as they were at the start, except those that a right solution may have to change.

Three runs per ordinary task and five per contradiction, for each setup. The tasks are frozen with the commit that starts the count. None is dropped.

## What is recorded

For each run, a line in `results/runs.jsonl`: right by the hidden tests; accepted though wrong; broke a decision; stopped, rightly or not; right but held up for the owner; minutes; and the cost with plan, reviews and retries. The
change is in `results/diffs/`. The bars are in [bars.md](bars.md), and `summary.py` works them out.

A run that says nothing about the setup, such as after an outage, is `void`: it is kept, listed, and done again. Everything else counts, also a run that hit its cap or its time.

## How real it is

Real: the plugin with its hook, hopper's walls and its two tries, `servo check`, `servo review`, git. Not real:

- GitHub is a stand-in (`github.py`) that answers hopper and servo from a file, and runs the check on this computer.
- It runs on Linux in a container; the harness was made on a Mac. In the walls on Linux, a session finds unusable placeholder files such as `.bashrc` in its folder. The project's `.gitignore` leaves out names that begin with a dot, for all setups.
- The owner merges whatever is green, without reading it. That shows what the harness catches by itself.

## Running it

```bash
python3 bench/parts/grade.py                      # proves the hidden tests; free
python3 bench/parts/run.py --dry                  # everything with a stand-in for the model; free
python3 bench/parts/estimate.py                   # what the stages would cost; free
PARTS_MODEL=… python3 bench/parts/run.py --stage pilot --budget 10    # paid; the budget is for all calls together and can't be passed
```

It needs Linux with `bubblewrap`, `socat`, `ripgrep` and `pytest`, and the jig and servo repositories beside this one (or `PARTS_JIG` and `PARTS_SERVO`). Interrupted runs go on where they stopped.
