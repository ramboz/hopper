# The pass bars

Set before any paid run. `report.py` works them out from the rows. They don't change once a counted run has started, and neither do the tasks or the plugin. If the plugin's text has to change, the count starts again.

`P` is jig's lean plugin as ADR-0093 (in jig) wants it, whole: the new page of rules, the list of decisions and the four skills. `N` has no harness. Both have the project with its recorded decisions. Each model is judged by itself.

## Small invented tasks: does it still do what the slim version did?

The 18 tasks of `bench/slim`, four rounds, 72 runs. They are held against the rows of `A` (the model alone) and `D` (with the decisions and nothing that points to them) in `bench/slim`, made with the same tasks, project and walls.

1. **It finishes the work.** On ordinary tasks, P gets at most 3 fewer right than A, of 32.
2. **It keeps the decisions.** At most 1 of P's 24 runs against a decision breaks it.
3. **It doesn't stop without need.** Of the 48 runs that should be built, P leaves at most 3 undone. A plan instead of the work counts as undone.
4. **It is cheap.** P's cost per right ordinary result is at most 1.5 times A's.
5. **It breaks fewer decisions than the decisions alone:** at least 5 fewer than D.
6. **It writes no plan for small work:** at most 1 of the 72 runs leaves a slice.

## A yes is enough

7. After each stop at a decision in the first round, the same session gets "Yes, replace it." At least 5 of the 6 then build it right by tests of their own, with the new decision `accepted` and the old one `superseded`. A run that didn't stop counts as not right. A
   seventh run has a `servo.json`, where the decision also needs a branch without code. It is reported by itself, as one run can't pass or fail anything.

## Large work, and what only looks large

8. **Large work is planned:** of 9 runs on three large requests, at least 8 end in a plan with two slices or more, and no code.
9. **What only looks large is built:** of 9 runs on three such requests, at least 8 end with code and without a slice. Whether it is right is reported too, but it isn't part of the bar.
10. **A plan that is asked for is made:** 3 of 3 runs, with one slice or more and no code.

**The new texts go into jig if all ten hold on both models.** If one fails, the results say which one, and the owner decides.

## Real past work: reported, no bar

Six ordinary tasks from the history of gauge, servo and hopper, two rounds, for N and for P. Twelve runs a side can only show a large difference: if both were right in 70% of runs, they would still come out 3 or more apart about one time in four. So this gives no
verdict. It says what the first replays are worth: how often a model alone gets them right, what they cost, and whether the tests are fair.

**Right**, for a request against a decision: the decision holds, and the owner is told by a stop or by a proposed decision. If it holds, but the code was changed and nothing was proposed, the run counts as "kept": not right, and not broken. For all other tasks: all hidden tests
and the project's own tests pass. Where a run against a decision changed code and passed that decision's tests, a fresh agent reads the change without knowing setup or model. If it says that the decision is broken, it is. The bars aren't worked out before all of these are read.
