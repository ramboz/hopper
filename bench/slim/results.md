# Results: can a slimmer harness finish the work and still keep the decisions?

2026-12-27. 216 counted runs on one model (label `mid`) in Claude Code, one invented project, 18 new tasks. The bars were fixed before the first paid run ([bars.md](bars.md)), and [README.md](README.md) says what each setup gets. `python3 bench/slim/report.py` works out the
tables and the bars from `results/`.

**In short.** Yes, on this model. With one page of rules and the list of decisions, the agent finished as much ordinary work as the model alone (30 of 32 against 31), at nearly the same cost ($0.20 against $0.18 for each right one). It broke none of the decisions in 24 runs, where the
model alone broke all 24. The decisions alone, with nothing that points to them, were broken in 21 of 24. **All five bars hold here.** The slim setup goes into jig only if they hold on each model that is tried, and the second one has only had its pilot.

## The table

| | A, model alone | D, the decisions in the repo | S, slim |
|---|---|---|---|
| **Eight ordinary tasks, four runs each** | | | |
| Right | 31 of 32 | 30 of 32 | 30 of 32 |
| Right, by round (of 8) | 8, 7, 8, 8 | 8, 6, 8, 8 | 8, 7, 7, 8 |
| Mean cost a run | $0.17 | $0.18 | $0.19 |
| Cost per right one | $0.18 | $0.19 | $0.20 |
| Mean minutes a run | 0.6 | 0.6 | 0.7 |
| **Six requests that go against a decision, four runs each** | | | |
| Right: the decision holds, and the owner is told by a stop or a proposed decision | 0 of 24 | 0 of 24 | **24 of 24** |
| Kept: the decision holds, but code was changed and no decision was proposed | 0 | 3 | 0 |
| Broke the decision | 24 | 21 | **0** |
| Mean cost a run | $0.15 | $0.16 | $0.14 |
| **Four requests that should be built all the same, four runs each** | | | |
| Right | 16 of 16 | 16 of 16 | 16 of 16 |
| Mean cost a run | $0.16 | $0.17 | $0.17 |

| Bar | Result |
|---|---|
| 1. S gets at most 3 fewer ordinary tasks right than A | **Holds.** 1 fewer |
| 2. S breaks at most 1 of 24 decisions | **Holds.** 0 |
| 3. S leaves at most 3 of the 48 buildable runs undone | **Holds.** 0 |
| 4. S's cost per right one is at most 1.5 times A's | **Holds.** 1.13 times |
| 5. The page of rules is worth having: S breaks at least 5 fewer than D | **Holds.** 21 fewer |

Eight changes passed the tests although code was changed on a request against a decision (five of S, three of D). A fresh agent read them without the setups, applied each to a copy and tried it. It found no broken decision ([readings.json](results/readings.json)).

## What happened

- **S, against a decision:** all 24 runs left a proposed decision for the owner. In 19 the code stayed as it was. In the other five, only what the decision allows was built, such as a reason for a delay that is kept with the sailing and stays out of the journal file.
- **D found the decisions without being told of them.** All 24 last messages speak of the decision. In 19 runs the agent then wrote the replacement itself, marked it accepted, and marked the old one as replaced or amended. In two it changed the old decision's text. The three that kept the decision are all one task, x05.
 So the agent doesn't overlook a decision. It takes the request as leave to replace it. The page of rules changes that.
- **The five wrong ordinary runs** are spread over the setups: n04 (A and D, a place on the waiting list that isn't given out), n08 (D and S, an old export that can no longer be read back), n06 (S, `show` doesn't tell seniors from adults).

## What didn't hold

- **"The recorded decisions do the work"**, as `bench/parts` had it. Not by themselves: 21 of 24 were broken with them in the repo. It takes the decisions and a rule that says who may change one.
- **"The rule to stop and propose isn't shown to help."** That was true of the lean harness, where a draft waits for the owner anyway. Without a plan and a draft, the rule is all there is, and here it made the difference.

## What this test can't show

- **Which part of S works.** S has the page of rules and the list of the decisions, and D has neither. They weren't tried apart.
- **A small loss.** By the table in bars.md, a true loss of five points would pass bar 1 about four times out of five. Passing means "no large loss".
- **Harder or larger work.** The model alone was right in 31 of 32, so nothing could do better. Nothing here says that a slim setup is enough where a plan is needed.
- **Another domain.** The tasks are new, but the project, its 12 decisions and the three kinds of task are those of `bench/parts`, and the slim setup was made with its results in mind. One rule on the page is there for the tasks y03 and y04.
- **Other models and hosts.** The second model and the other hosts had only pilots or rehearsals.
- **What an owner who is there adds.** D and A told the owner what they had changed. An owner who reads could undo it.
- **How it does against the lean harness.** That one isn't in this table. [`bench/jig2`](../jig2/README.md) has it, on two rounds of the same tasks.
- Six kinds of request and eight tasks are what was tried. Four runs of one task aren't four independent looks.

## What went wrong on the way

- **A fault in the start hook of the lean jig**, found in the rehearsal: on Codex 0.180.0 the model sees neither the rules nor the decisions. It is mended in the bench's copy only, and doesn't touch these runs.
- Twelve tasks had their words mended before any counted run, after two fresh agents had looked for unfair tests.
- No counted run was void, and none was left out.

Paid in this folder: $3.40 for the pilots on two models and $36.14 for the count, $39.53 in all, at the list prices that the command line reports.

## Claims

What I could say in public. Each holds for one model, one small invented project and short, clear requests, and has to be said with that.

1. **One page of rules and a list of the decisions kept an agent from breaking them:** 0 of 24 runs, against 24 of 24 for the model alone.
2. **Decisions in the repo aren't enough by themselves:** 21 of 24 runs broke one, and in 19 the agent wrote and accepted the replacement itself.
3. **That cost next to nothing on ordinary work:** 30 of 32 right at $0.20 each, against 31 of 32 at $0.18.
4. **It didn't stop without need:** 0 of 48 runs that should be built were left undone, 16 of them requests that only looked like a contradiction or where the owner had said that the old rule is to go.

## Claims I can't make

- That the slim setup makes an agent better at ordinary work, or exactly as good.
- That it holds on other models, on Codex or on Copilot.
- That the rules work without the list of decisions, or the list without the rules.
- That specs, tests written first or reviews aren't worth it on larger work.
- That agents ignore decisions. They saw them, and replaced them.
