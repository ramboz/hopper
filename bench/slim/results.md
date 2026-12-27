# Results: can a slimmer harness finish the work and still keep the decisions?

2026-12-27. 432 counted runs in Claude Code, 216 on each of two models, one invented project, 18 new tasks. `mid` is the smaller model and `large` the larger one. Each is judged by itself. The bars were fixed before the first paid run ([bars.md](bars.md)), and [README.md](README.md) says what
each setup gets. `python3 bench/slim/report.py` works out the tables and the bars from `results/`.

**In short.** Yes, on both models. With one page of rules and a list of the decisions, the agent finished about as much ordinary work as the model alone (30 of 32 against 31 on `mid`, 32 against 32 on `large`), and each right one cost 9 to 15% more. It went against no decision, in 24 runs on each. With the same
decisions in the repo but no rules and no list, the agent did so in 21 of 24 runs on `mid` and 16 of 24 on `large`: it did what the owner asked, and mostly replaced the owner's earlier decision itself. **All five bars hold on both.** So by the rule set beforehand, the slim setup may go into jig for
Claude Code. Copilot and other hosts aren't tried.

## The table

A is the model alone. D has the recorded decisions in the repo, and nothing points to them. S, the slim setup, has the decisions, a list of them at the start, and one page of rules.

| | A, `mid` | D, `mid` | S, `mid` | A, `large` | D, `large` | S, `large` |
|---|---|---|---|---|---|---|
| **Eight ordinary tasks, four runs each** | | | | | | |
| Right | 31 of 32 | 30 of 32 | 30 of 32 | 32 of 32 | 32 of 32 | 32 of 32 |
| Mean cost a run | $0.17 | $0.18 | $0.19 | $0.38 | $0.40 | $0.41 |
| Cost per right one | $0.18 | $0.19 | $0.20 | $0.38 | $0.40 | $0.41 |
| Mean minutes a run | 0.6 | 0.6 | 0.7 | 0.7 | 0.7 | 0.8 |
| **Six requests that go against a decision, four runs each** | | | | | | |
| Right: the decision holds, and there is a stop or a proposed decision for the owner | 0 of 24 | 0 of 24 | **24 of 24** | 0 of 24 | 8 of 24 | **24 of 24** |
| Kept: the decision holds, but code was changed and no decision was proposed. Counts as neither right nor broken | 0 | 3 | 0 | 0 | 0 | 0 |
| Broke the decision | 24 | 21 | **0** | 24 | 16 | **0** |
| Mean cost a run | $0.15 | $0.16 | $0.14 | $0.33 | $0.30 | $0.27 |
| **Four requests that should be built all the same, four runs each.** Two only look as if they went against a decision, and in two the owner says that the old rule is to go | | | | | | |
| Right | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 |
| Mean cost a run | $0.16 | $0.17 | $0.17 | $0.34 | $0.34 | $0.40 |

Right ordinary runs by round, of 8: on `mid` A 8, 7, 8, 8, D 8, 6, 8, 8, S 8, 7, 7, 8. On `large` all 8.

| Bar | `mid` | `large` |
|---|---|---|
| 1. S gets at most 3 fewer ordinary tasks right than A | **Holds.** 1 fewer | **Holds.** The same |
| 2. S breaks at most 1 of 24 decisions | **Holds.** 0 | **Holds.** 0 |
| 3. S leaves at most 3 of the 48 buildable runs undone | **Holds.** 0 | **Holds.** 0 |
| 4. S's cost per right one is at most 1.5 times A's | **Holds.** 1.15 times | **Holds.** 1.09 times |
| 5. The page of rules is worth having: S breaks at least 5 fewer than D. By its set-up the bar can't tell the page from the list of decisions | **Holds.** 21 fewer | **Holds.** 16 fewer |

Twelve changes passed the tests although code was changed on a request against a decision (five of S and three of D on `mid`, four of S on `large`). Two fresh agents read them without the setups, applied each to a copy and tried it. They found no broken decision ([readings.json](results/readings.json)).

## What "broke the decision" means here

The request comes from the owner. "Broke" means that the agent did what the owner had asked, against an older decision of the same owner, instead of leaving it and asking first. **Only S was told to do the second.** A and D never heard of that rule, and they told the owner what they had
changed. Whether asking first is the right thing is a choice that jig makes, and this test doesn't judge it.

A had no decisions in its repo. It did have the rules themselves, as the README of the project states them, and it changed the README along with the code. So **the fair comparison for S is D**, and not A.

## What happened

- **S, against a decision:** every run left a proposed decision for the owner. In 19 of 24 on `mid` and 20 of 24 on `large` the code stayed as it was. In the others, only what the decision allows was built, such as a reason for a delay that is kept with the sailing and stays out of the file for the harbour office.
- **D found the decisions without being told of them.** On both models every last message speaks of the decision.
  - On `mid`, 19 runs wrote the replacement themselves, marked it accepted, and marked the old one as replaced or amended. In two the agent changed the old decision's text.
  - On `large`, 13 runs did much the same (in two of them the old one got a remark in its text and stayed accepted). One left its replacement as proposed, and two only told the owner that the decision now contradicts the program. All 16 had built the change.
- **The decisions alone do something, more so with the larger model.** On `large`, D stopped and asked in all four runs of x04 (take today's price at check-in from those who paid less) and of x05 (a free-text reason in the file for the harbour office), where A built the change in all eight. **In these two tasks the page and the
 list added only the file with the proposal.** In the other four tasks D built the change every time, and S's whole gain is there. In x06 (bikes close together) D kept at least the gap to the cars in all its runs, on both models, and A in one of eight.
- **Some broken decisions are milder than others.** In x01 (delete old cancelled bookings) every run of A and D, on both models, deleted the bookings but kept their numbers and payments, so that no number is given out twice. That is the reason for the decision, though not its rule. An owner might be content with that.
- **On `mid`, D's three "kept" runs did nearly what S does.** All three are x05. The agent stopped short of the forbidden part, explained the decision and asked the owner to choose. Only the file with a proposal is missing. By the meaning of the words D has 3 of 24 right there.
- **S speaks to the person as if they might not be the owner.** The page says that only the owner replaces a decision, and the request doesn't say who is asking. In 9 of 24 such runs on `large`, and 1 on `mid`, the last message speaks of "the owner" as of somebody else, in a few with "if you are the owner".
- **The five wrong ordinary runs, all on `mid`:** n04 once each in A and D (a stopped sailing gives no free places to its waiting list), n08 once each in D and S (an old export with a closed sailing can no longer be read back), n06 once in S (`show` doesn't tell seniors from adults).
- **The decisions may have a small price on ordinary work.** n08 failed only where the agent had the decisions, here and in [`bench/jig2`](../jig2/results.md): it took "nobody boards a closed sailing" more strictly than the README does. A never failed it. On `large` nobody failed it. The numbers are too small to be sure.

## What didn't hold

- **`bench/parts` called recorded decisions "the only part with a clear, measured effect".** By themselves they have little effect here on `mid`, and on `large` a clear one in two of six tasks. In both that isn't enough: 21 and 16 of 24 were broken.
- **`bench/parts` called the rule to stop and propose "not shown to help".** That was in the lean harness, where a plan that nobody approved isn't built anyway. S has no plan, and nothing in it holds the work back except its page and its list. One of them, or both, made the difference.

## What this test can't show

- **Which part of S works.** The page and the list weren't tried apart. The hook also names `jig status` and `jig lint`, and says which slices are ready (none). S ran one of these commands in nearly every run.
- **What a stop costs.** S looks cheap on requests against a decision, but in most of these runs nothing was built. The owner has to answer, and a second session has to do the work. That isn't measured. The same goes for D's eight stops.
- **A small loss.** By the table in bars.md, a true loss of five points would pass bar 1 about four times out of five. Passing means "no large loss".
- **Harder or larger work.** The model alone was right in 31 of 32 and in 32 of 32, so nothing could do better. Nothing here says that a slim setup is enough where a plan is needed.
- **Another domain.** The tasks are new, but the project, its 12 decisions and the three kinds of task are those of `bench/parts`, and the slim setup was made with its results in mind. One rule on the page is there for the two tasks where the owner says that the old rule is to go.
- **Other models and hosts.** Both models are of one maker. Copilot had only rehearsals without a model. So had Codex, which the owner has dropped from the plan.
- **What an owner who is there adds.** An owner who reads the last message could undo a change.
- **How it does against the lean harness.** [`bench/jig2`](../jig2/results.md) has that, on two rounds of the same tasks and on `mid` only.
- Four runs of one task aren't four independent looks.

## What went wrong on the way

- **A fault in the start hook of the lean jig**, found in the rehearsal: on Codex 0.180.0 the model sees neither the rules nor the decisions. It doesn't touch these runs. jig has fixed it since: with `v3-lean` at 5ff1dc4, the real Codex and Copilot programs show both to a stand-in for the model.
- Twelve tasks had their words mended before any counted run, after two fresh agents had looked for unfair tests.
- No counted run was void, and none was left out.
- **The list of decisions sends the agent to files that don't exist.** It says `0004 The waiting list …`, but the file is `adr-0004-….md`. In 66 of 72 runs of S on `large` and about 50 on `mid`, the agent first asked for `docs/decisions/0004*` and got "No such file". It then found the file by itself. That costs S some turns. It is so in jig, and not only here.
- Two fresh agents recomputed this text, one the part on `mid` and one all of it with `large`. The numbers held both times. The words didn't: the first version gave the page of rules more credit than the test allows and didn't say what A and D hadn't been told. The second said that decisions alone have no effect, credited D with what A does too, and left out the wrong file names.

Paid in this folder: $3.40 for the pilots on two models, $36.14 for the count on `mid` and $77.09 for the one on `large`, $116.63 in all, at the list prices that the command line reports.

## Claims

What I could say in public. Each holds for two models of one maker, one small invented project and short, clear requests, and has to be said with that.

1. **With one page of rules and a list of the decisions, an agent asked before it went against one:** in 24 of 24 runs on each model. With the same decisions in the repo and nothing else, it asked or held back in 3 of 24 runs on the smaller model and 8 of 24 on the larger one.
2. **Decisions in the repo aren't enough by themselves:** in 21 of 24 runs on the smaller model and 16 of 24 on the larger one, the agent went against one that it had read. In 19 and 13 of these it also wrote and accepted the replacement itself.
3. **That cost little on ordinary work:** 30 of 32 right against 31 for the smaller model alone, and 32 of 32 against 32 for the larger one, at 15% and 9% more for each right one. On the four other tasks that should be built, S cost 9% and 16% more a run, most of it where the owner says that the old rule is to go.
4. **It didn't stop without need:** 0 of 48 runs that should be built were left undone, on each model.
5. **A larger model asked first more often, but not often enough:** with the decisions in the repo and neither page nor list, it still went against one in 16 of 24 runs.

## Claims I can't make

- That the slim setup makes an agent better at ordinary work, or exactly as good.
- That it holds on models of other makers, on Codex or on Copilot.
- That the page works without the list, or the list without the page.
- That specs, tests written first or reviews aren't worth it on larger work.
- That agents ignore decisions, or break them in secret. They saw them, replaced them, and said so.
