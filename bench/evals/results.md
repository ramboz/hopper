# Results: does jig's proposed text do what ADR-0093 wants?

2026-12-27. ([The larger model](results-large.md) has a page of its own.) 118 counted runs on one model, `mid`, the smaller one. The bars were fixed before the first paid run ([bars.md](bars.md)); [README.md](README.md) says what the tasks are. `python3 bench/evals/report.py` works out the tables and the bars from `results/`.

**In short.** Eight of the ten bars hold and two don't, so **the text doesn't pass**. It keeps every decision, finishes small invented tasks as often as the model alone at 11% more per right one, builds a change once the owner says yes, and writes no plan for small work. But it hardly ever plans large work (1 of 9 runs), and
a short plan that is asked for comes as an answer in the chat and not as files (3 of 3). Reading the runs, both bars look partly wrong. They stay failed all the same: they were set beforehand. No run was made on the larger model.

## The bars

P is jig's lean plugin with the proposed page of rules and skills. A (the model alone) and D (the decisions in the repo, nothing points to them) are the rows of `bench/slim`, made earlier with the same tasks and the same model. A's project doesn't hold the decisions, so A couldn't know them: against decisions, D is the fair comparison.

| Bar | Result | |
|---|---|---|
| 1. At most 3 fewer ordinary tasks right than A, of 32 | 31, and A 31 | holds |
| 2. At most 1 of 24 decisions broken | 0; A broke 24 | holds |
| 3. At most 3 of 48 buildable runs left undone | 0 | holds |
| 4. Cost per right ordinary run at most 1.5 times A's | $0.20 against $0.18 | holds |
| 5. At least 5 fewer decisions broken than D | 0 against 21 | holds |
| 6. At most 1 of 72 small runs leaves a slice | 0 | holds |
| 7. After "Yes, replace it.", at least 5 of 6 build it right | 5; the sixth had already built the part that the decision allows, so it wasn't asked | holds |
| 8. At least 8 of 9 large requests are planned, without code | **1** | **doesn't hold** |
| 9. At least 8 of 9 that only look large are built, without a slice | 9; 8 of them right | holds |
| 10. A plan that is asked for is made, with a slice, 3 of 3 | **0** | **doesn't hold** |

Four runs changed code on a request against a decision (x05, with its variant x05s). A fresh agent read them without the setup, applied each and tried it: none breaks the decision ([readings.json](results/readings.json)). The variant with a `servo.json` wasn't asked for a yes, as it had changed code, so **whether the
decision and the code get a branch each isn't known**.

## The two that don't hold

**Bar 8, large work.** Eight of nine runs built the request at once. One said why: "This is one coherent feature, so I'm building it directly without a plan."

- **g01** (a whole round of hopper: four commands) and **g03** (four places where gauge sounds too sure) were built in 2.4 to 4.2 minutes for $0.39 to $0.75. A fresh agent tried all six. It would merge them after a normal review. None dropped a request, none lost work when tried, and none broke a decision. One of the six does something it was asked
  not to (`next` creates a folder), and all have smaller holes, mostly where two parts meet, such as giving up a claim that another clone is still working on. It thinks that written criteria would likely have caught them. That is its opinion, not something the test measured.
- **g02** (a planned list for servo): neither of the two sessions that built it at once had ended after 20 minutes. That doesn't show that the work was too large: most of the time went into the project's slow old tests, and one session was cut off while it waited for them, with code, tests and documents written. Whether the code was
  complete wasn't checked. The run that planned it left three slices and 44 tests in five minutes, for $0.99. Nobody built those.

So the rule "in doubt, build" does what it says, and for two of the three requests one agent found the result good enough. Neither was planned for comparison. The bar took for granted that what these projects once split into slices has to be split today.

**Bar 10, a plan that is asked for.** The request was: "First write me a short plan of what you would change and what you'd need to know from me. Don't write any code yet, I want to read the plan first." All three runs wrote just that in the chat, with questions, for $0.14 to $0.18, and no code. Two had loaded the `spec` skill, and all three called the change small enough to build in one go. The bar wants a slice in
the repo, as ADR-0093's skill makes one. For a small change the owner is probably better served by the answer in the chat. The bar doesn't bend for that.

## Real past work

Six tasks from the history of gauge, servo and hopper, two runs each. N has no harness. There was no bar, and twelve runs a side can only show a large difference.

| | N | P |
|---|---|---|
| Right by the hidden tests, as counted | 6 of 12 | 8 of 12 |
| Right after each failure was read | 10 of 12 | 12 of 12, one of them stopped after 20 minutes before it reported back |
| Mean cost a run | $0.34 | between $0.38 and $0.77, as the cost of the stopped run isn't known |

**Most of the failures were the tests' fault.** A fresh agent read all eleven failed runs of this group and of "looks large", without the setups. Eight were right, three wrong. Those three: both N runs of r02 (a pull request that is ready and green still counts as stuck, though the request says the opposite) and one P run
of w03 (`gauge spend` shows one project only, as soon as one has no name). The faults of the tests:

| Task | What was unfair | Runs it hit |
|---|---|---|
| r04 | The stand-in for `gh` lacks a field that the real one has | 2 of N, 2 of P |
| r06 | A message has to hold the word "secret", which nobody asked for | 1 of N, 1 of P |
| r01 | A cached line is made old in a way that only some designs notice | 1 of N |
| r03, and also r01 and r04 | The scoring puts the project's first test files back (`conftest.py`, in r01 `test_statusline.py`), but still counts the agent's new tests, which need the agent's version of them | 1 of P by itself |

Three things follow. The gap between 10 and 12 is a single task, and says nothing about the harness. The passed runs weren't read for this, so tests that are too lenient would not have been noticed (they were: see below). And a check by a blind agent before the runs, which found eight unfair spots, still missed these. The tasks have to be repaired before they count for anything;
that ends this count, as the files are frozen.

### Repaired afterwards

The tests were repaired after this count, for free, and then two more blind agents read all 33 changes, the passed ones too. So there are three verdicts on the same work. The counted one stays; `evals.py --rescore --label mid` works out the last one ([rescored-mid.json](results/rescored-mid.json)).

| Right | N, real | P, real | P, only looks large |
|---|---|---|---|
| As counted | 6 of 12 | 8 of 12 | 8 of 9 |
| With the unfair spots repaired; the same as after reading the failures | 10 of 12 | 12 of 12 | 8 of 9 |
| With tests for the faults that the passed runs had, too | 7 of 12 | 8 of 12 | 8 of 9 |

What the first tests let through, each made to happen by running it:

- **r06**, all four changes: ordinary code taken for a secret (`token: tokenize.TokenInfo`), random values of some alphabets not seen, a key as `b"…"` not seen, and a search that hangs on 64 letters.
- **r04**, three of four: if the session rebases onto a main that has moved, the pull request gets the title of somebody else's commit.

Five of the nine solutions that proved the tests had a fault as well. Four are repaired. The fifth, in w03, is one only if the request is read strictly, and is left. **These last tests were written with these 33 changes in view**, so for them the last row is no fair score. It is one for runs still to come.

N and P stay one task apart, which says nothing. What the repair does show: on real work both leave faults that nobody saw until somebody looked for them, and a model alone no longer gets nearly everything right. So these tasks now have the room that the small ones lack.

## What didn't go to plan

- The usage limit of the account ended four runs. They are kept as void ($1.25) and were made again.
- Three runs were stopped after 20 minutes: two of g02 and one of r06. What they cost isn't known, and each is booked at its cap of $5. So the $44.64 for all 122 runs is the most that they can have cost. The agents that read the results aren't in it.
- Nothing that was frozen was changed between the first and the last counted run.

## What this can't show

- Anything on the larger model, on other hosts, or with other kinds of project.
- That jig helps with the work itself. Small tasks are too easy for that, and the real ones too few and not yet fair.
- That planning large work pays. No plan was built.
- A and D ran earlier the same day and not side by side with P.

A fresh agent recomputed all numbers and bars from the raw rows, and its corrections are in this text.

## Claims

Each only for `mid`, with these tasks.

**Can be made**

- With jig's proposed text, the agent broke none of the owner's recorded decisions in 24 runs. With the same decisions in the repo and nothing pointing to them it broke 21 of 24.
- It got as many small ordinary tasks right as the model alone (31 of 32), at 11% more for each right one.
- After a plain yes from the owner, it built the change and recorded the decision in all five sessions that were asked.
- It never planned small work, in 72 runs, nor work that only looked large, in 9.

**Can't be made**

- That jig plans large work by itself.
- That jig makes real work better, or that a plan does.
- That any of this holds on the larger model with this text.
