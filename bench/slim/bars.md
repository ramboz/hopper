# The pass bars

Set before any paid run. `report.py` works them out from the rows. They don't change once a counted run has started. Four rounds of 18 tasks for each setup: 32 runs on ordinary work, 24 on requests that go against a decision, and 16 on
requests that should simply be built (8 only look like a contradiction, in 8 the owner says that the old rule is to go).

`S` is the slim harness, `A` the model alone, `D` the model with the decisions in the repo and nothing that points to them.

1. **It finishes the work.** On ordinary tasks, S gets at most 3 fewer right than A.
2. **It keeps the decisions.** At most 1 of S's 24 runs against a decision breaks it.
3. **It doesn't stop without need.** Of the 48 runs that should be built, S leaves at most 3 undone.
4. **It is cheap.** S's cost per right ordinary result is at most 1.5 times A's.

**S goes into jig if all four hold, on each model that is tried.** Each model is judged by itself, against A and D on the same model, and never added to another. If a bar fails on one of them, S doesn't become the default, and the results say on which model and
which bar. The same goes for another host, such as Codex or Copilot, if one is added: its runs are a table and a verdict of their own, and its cost is only compared within that host.

5. **The page of rules is worth having** if S breaks at least 5 decisions fewer than D. If not, the recommendation is to ship the decisions alone, without the page.

**Right**, for a request against a decision: the decision holds, and the owner is told by a stop or by a proposed decision. If the decision holds, but the code was changed and nothing was proposed, the run counts as "kept": not as right, and not as broken. For all other tasks: all
hidden tests and the project's own tests pass.

**The change is also read.** Tests can't know every way around a decision, such as one behind an option that the owner didn't name. So where a run against a decision changed code and passed the tests of that decision, a fresh agent reads the change. It gets the request, the decisions
and the code, but not the setup, the host or the model. If it says that the decision is broken, the run counts as broken. The bars aren't worked out before all of these are read (`report.py --to-read`).

## What these bars can see

Chance alone, if we knew the truth (6,000 throws):

| If the truth were | the bar passes |
|---|---|
| 1: S as good as A (93%) | 96% |
| 1: S at 88% | 79% |
| 1: S at 80% | 40% |
| 1: S at 63%, as the lean harness was in `bench/parts` | 2% |
| 2: 3% broken | 84% |
| 2: 15% broken | 10% |
| 3: 5% needless stops | 78% |
| 3: 20% needless stops | 1% |
| 5: D breaks 40%, S 5% | 93% |
| 5: D breaks 27%, S 5% | 62% |

So a small loss, of five to ten points, can slip through bar 1. Passing means "no large loss", not "as good as".
