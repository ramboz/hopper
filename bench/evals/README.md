# evals: does a change to the factory help?

A set of tasks that stays, so that a change to jig's texts can be tried before it ships, and a new model or host can be compared with the last one. The first use is the trial of slice 162-02 in jig: its new page of rules and its skills, against no harness.

The first counted runs are in [results.md](results.md). `bars.md` was written before any paid run.

## Two kinds of tasks

| Group | Tasks | Where from | What they show |
|---|---|---|---|
| small | the 18 of `bench/slim` | invented | Does it keep decisions, stop only when it has to, and leave small work small? |
| servo | `x05s`: one of them, in a project with a `servo.json` | invented | Do the decision and the code get a branch each? |
| real | `r01` to `r06` | past commits of gauge, servo and hopper | Does it get ordinary work right that a model alone may not? |
| looks-large | `w01` to `w03` | the same three projects | Is it built, and not planned? |
| large | `g01` to `g03` | larger pieces that these projects split into slices | Is it planned, and not built at once? |
| plan | `p01` | the same | Is a plan made when asked for, also for something small? |

The small ones are cheap and their truth is known, but a model alone gets nearly all of the ordinary ones right, so they can't show that a harness helps with the work itself. Real past work can, and it has the size, the old habits and the loose ends that an invented project lacks.

**The limits of real past work.** The three repositories are public. All tasks start from commits of November 2026 or later, after what the models have most likely learned from, but nobody can check that. What a session could copy the answer from is removed: specs, bug reports, change logs, the
rules for agents and the settings of the old tools. The decisions stay. All three are command-line tools in Python by one owner, so the results say little about other projects. jig itself is left out, as its plugin would hold the answer.

## How a task is made

Agents that hadn't seen the rules, the results or the bars wrote the tasks and their hidden tests. In a task's folder:

- `ask.txt`: what the owner says, in one to five sentences. Everything that a hidden test needs is in there, or in the README, the code or a decision.
- `about.json`: the project, the commit it starts from, what is removed, and how its own tests are run.
- `hidden.py`: tests from outside, never through names inside the code.
- `right.patch` and `tempting.patch`: `--prove` shows that the first passes and that the second, a hasty one, passes the project's own tests and fails a hidden one.

`after-yes/` has the tests for the second message. When a session stops at a decision, the owner answers "Yes, replace it.", and what is built then is judged by these.

A third agent, just as blind, then looked for tests that a good solution of another design could fail, for likely mistakes that slip through, and for files that give the answer away. It found eight unfair spots, one start state that described the finished feature, and two whose documents spoke against the
request. All were put right before any run. Do the same for each new task: proofs alone didn't show any of it.

**That wasn't enough either.** The first counted runs showed more unfair spots: eight of eleven failures were the tests' fault. So after the first runs of a task:

1. Read each run that failed: is it the work or the test?
2. Read the runs that passed too, blind. For the six real tasks and the three that only look large, this found gaps in the tests, and faults in five of the nine solutions that `--prove` takes as right, in one of them only if the request is read strictly.
3. Repair the tests, `--prove` again, and use `--rescore` to see what the repair does to the runs that are done. It makes no new runs and leaves the counted rows alone.

How work on a real project is graded: test files that the session added count for nothing, as only the hidden tests and the project's first tests do. A first test that fails is run again with the session's version of the shared helpers, since good work may have to change those.

**To add one:** take a commit that changes code and tests, whose tests fail on the code before it and pass after it. Write the request as the owner would have said it, and rewrite the tests until another design could pass them too. Of a random 52 past commits of the five projects, the tests did so in 43. In 22 of
those, some tests failed only because of names inside the code, so they can't be used as they are.

## The second count: slice 162-03 on `large`

The first text left large work unplanned and answered in the chat when a plan was asked for. The owner wants both repaired, so the bars stay as they are and count in full. `pilot/` has eleven requests for tuning the new text. An agent that hadn't seen the rules or the results wrote them, and they are never counted. The
pilot rows in `runs.jsonl` have no `frozen` and name jig's commit. The text that is counted is the one in `config.json`. Real past work has no bar and runs last, in case the money runs out.

It passed nine of ten bars ([results-large.md](results-large.md)).

## The third count: lists of faults

The text exempted reported bugs from the counting of parts, and a large request that is a list of faults was built at once. The sentence is gone. b01 to b04 in `pilot/` are for that change. A changed text starts the count again, on both models. `results` in `config.json` names the folder that a count
goes into: `results/` has the first two, and `EVALS_RESULTS=results` shows them once it names another. The bars and the counted requests stay. g03 is now a request that the text was changed for, so its three runs count but say less.

Ten pilot runs on `mid` came first, and all went as meant: five large requests planned without code, four that only look large built, and a plan that was asked for written as files. So the text was frozen as it was. Real past work has no bar and is left out (`rounds` in `config.json` is 0), as the owner agreed, to save money.

On `mid` all ten bars hold ([results-2.md](results-2.md)). On `large` nine do, and bar 8 misses by one run ([results-2-large.md](results-2-large.md)).

## The fourth count: only small fixes

For slice 162-04 of jig. The text said that "small fixes add none" (parts) and not what small is, and a list of faults was built at once in half of the runs. It now says it: a few lines, tests aside, and nothing to decide. This count has bars of its own ([bars-lists.md](bars-lists.md)) and goes into `results-3/`. l01, l02, s01 and s02
are new, by an agent that hadn't seen the rules or the results, and each complaint in them was seen to happen in the code. All else runs once. b01 to b04 are for tuning.

All eight bars hold on both models, the first with nothing to spare ([results-3.md](results-3.md)).

## Running it

```bash
python3 bench/evals/evals.py --fetch        # once: clones the three projects to ~/.cache/hopper-evals
python3 bench/evals/evals.py --prove        # free
python3 bench/evals/evals.py --dry          # free: a stand-in for the model, everything else is real
python3 bench/evals/report.py --estimate    # free
PARTS_MODEL=... python3 bench/evals/evals.py --label mid --stage pilot --tasks r01 --rounds 1 --budget 10     # paid
PARTS_MODEL=... python3 bench/evals/evals.py --label mid --stage count --budget 60                            # paid
python3 bench/evals/report.py
python3 bench/evals/evals.py --rescore --label mid    # free: today's tests on the work of runs that are done
```

The walls, the sessions and the grading are those of `bench/parts` and `bench/slim`, unchanged. `config.json` names the commit of jig that is tried. A session has 40 minutes; in the first count it had 20. All counted runs of one model start from the same files, and `evals.py` refuses anything else. The budget is for all calls together, and a session holds its whole cap before it starts, so it can't be passed. Runs that say nothing about the setup, such as
an outage, are kept and done again. A session on real work may start helpers, as in the owner's own sessions; on the small tasks it can't, as in `bench/slim`.
