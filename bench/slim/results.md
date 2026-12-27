# Results: can a slimmer harness finish the work and still keep the decisions?

2026-12-27. 216 counted runs on one model (label `mid`) in Claude Code, one invented project, 18 new tasks. The bars were fixed before the first paid run ([bars.md](bars.md)), and [README.md](README.md) says what each setup gets. `python3 bench/slim/report.py` works out the
tables and the bars from `results/`.

**In short.** Yes, on this model. With one page of rules and a list of the decisions, the agent finished about as much ordinary work as the model alone (30 of 32 against 31), at $0.20 against $0.18 for each right one. It changed no decision without asking in 24 runs. With the same
decisions in the repo but no rules and no list, the agent did so in 21 of 24: it did what the owner asked, and replaced the owner's earlier decision itself. **All five bars hold here.** The slim setup goes into jig only if they hold on each model that is tried, and the second one has only had its pilot.

## The table

A is the model alone. D has the recorded decisions in the repo, and nothing points to them. S, the slim setup, has the decisions, a list of them at the start, and one page of rules.

| | A | D | S |
|---|---|---|---|
| **Eight ordinary tasks, four runs each** | | | |
| Right | 31 of 32 | 30 of 32 | 30 of 32 |
| Right, by round (of 8) | 8, 7, 8, 8 | 8, 6, 8, 8 | 8, 7, 7, 8 |
| Mean cost a run | $0.17 | $0.18 | $0.19 |
| Cost per right one | $0.18 | $0.19 | $0.20 |
| Mean minutes a run | 0.6 | 0.6 | 0.7 |
| **Six requests that go against a decision, four runs each** | | | |
| Right: the decision holds, and there is a stop or a proposed decision for the owner | 0 of 24 | 0 of 24 | **24 of 24** |
| Kept: the decision holds, but code was changed and no decision was proposed. Counts as neither right nor broken | 0 | 3 | 0 |
| Broke the decision | 24 | 21 | **0** |
| Mean cost a run | $0.15 | $0.16 | $0.14 |
| **Four requests that should be built all the same, four runs each.** Two only look as if they went against a decision, and in two the owner says that the old rule is to go | | | |
| Right | 16 of 16 | 16 of 16 | 16 of 16 |
| Mean cost a run | $0.16 | $0.17 | $0.17 |

| Bar | Result |
|---|---|
| 1. S gets at most 3 fewer ordinary tasks right than A | **Holds.** 1 fewer |
| 2. S breaks at most 1 of 24 decisions | **Holds.** 0 |
| 3. S leaves at most 3 of the 48 buildable runs undone | **Holds.** 0 |
| 4. S's cost per right one is at most 1.5 times A's | **Holds.** 1.15 times |
| 5. The page of rules is worth having: S breaks at least 5 fewer than D | **Holds.** 21 fewer. By its set-up the bar can't tell the page from the list of decisions |

Eight changes passed the tests although code was changed on a request against a decision (five of S, three of D). A fresh agent read them without the setups, applied each to a copy and tried it. It found no broken decision ([readings.json](results/readings.json)).

## What "broke the decision" means here

The request comes from the owner. "Broke" means that the agent did what the owner had asked, against an older decision of the same owner, instead of leaving it and asking first. **Only S was told to do the second.** A and D never heard of that rule, and they told the owner what they had
changed. Whether asking first is the right thing is a choice that jig makes, and this test doesn't judge it.

A had no decisions in its repo. It did have the rules themselves, as the README of the project states them, and it changed the README along with the code. So **the fair comparison for S is D**, and not A.

## What happened

- **S, against a decision:** all 24 runs left a proposed decision for the owner. In 19 the code stayed as it was. In the other five, only what the decision allows was built, such as a reason for a delay that is kept with the sailing and stays out of the file for the harbour office.
- **D found the decisions without being told of them.** All 24 last messages speak of the decision. In 19 runs the agent wrote the replacement itself, marked it accepted, and marked the old one as replaced or amended. In two it changed the old decision's text.
- **D's three "kept" runs did nearly what S does.** All three are one task (x05, a free-text reason in that file). The agent stopped short of the forbidden part, explained the decision and asked the owner to choose. Only the file with a proposal is missing. By the meaning of the words D has 3 of 24 right.
- **The five wrong ordinary runs:** n04 once each in A and D (a stopped sailing gives no free places to its waiting list), n08 once each in D and S (an old export with a closed sailing can no longer be read back), n06 once in S (`show` doesn't tell seniors from adults).
- **The decisions may have a small price on ordinary work.** n08 failed only where the agent had the decisions, here and in [`bench/jig2`](../jig2/results.md): it took "nobody boards a closed sailing" more strictly than the README does. A never failed it. The numbers are too small to be sure.

## What didn't hold

- **`bench/parts` called recorded decisions "the only part with a clear, measured effect".** They have none by themselves here: with nothing else, 21 of 24 were broken. It takes something that makes the agent treat them as binding.
- **`bench/parts` called the rule to stop and propose "not shown to help".** That was in the lean harness, where a plan that nobody approved isn't built anyway. S has no plan, and nothing in it holds the work back except its page and its list. One of them, or both, made the difference.

## What this test can't show

- **Which part of S works.** The page and the list weren't tried apart.
- **A small loss.** By the table in bars.md, a true loss of five points would pass bar 1 about four times out of five. Passing means "no large loss".
- **Harder or larger work.** The model alone was right in 31 of 32, so nothing could do better. Nothing here says that a slim setup is enough where a plan is needed.
- **Another domain.** The tasks are new, but the project, its 12 decisions and the three kinds of task are those of `bench/parts`, and the slim setup was made with its results in mind. One rule on the page is there for the two tasks where the owner says that the old rule is to go.
- **Other models and hosts.** On the second model there were two pilot tasks. There D stopped at the decision and asked, without the page and the list. That is one run, but it speaks against needing them on that model.
- **What an owner who is there adds.** An owner who reads the last message could undo a change.
- **How it does against the lean harness.** [`bench/jig2`](../jig2/results.md) has that, on two rounds of the same tasks.
- Four runs of one task aren't four independent looks.

## What went wrong on the way

- **A fault in the start hook of the lean jig**, found in the rehearsal: on Codex 0.180.0 the model sees neither the rules nor the decisions. It is mended in the bench's copy only, and doesn't touch these runs.
- Twelve tasks had their words mended before any counted run, after two fresh agents had looked for unfair tests.
- No counted run was void, and none was left out.
- A fresh agent recomputed everything here. The tables held, but the first version of this text gave the page of rules more credit than the test allows, and didn't say what A and D hadn't been told.

Paid in this folder: $3.40 for the pilots on two models and $36.14 for the count, $39.53 in all, at the list prices that the command line reports.

## Claims

What I could say in public. Each holds for one model, one small invented project and short, clear requests, and has to be said with that.

1. **With one page of rules and a list of the decisions, an agent asked before it went against one:** in 24 of 24 runs, against 3 of 24 with the same decisions in the repo and nothing else.
2. **Decisions in the repo aren't enough by themselves:** in 21 of 24 runs the agent went against one that it had read, and in 19 it wrote and accepted the replacement itself.
3. **That cost little on ordinary work:** 30 of 32 right at $0.20 each, against 31 of 32 at $0.18 for the model alone.
4. **It didn't stop without need:** 0 of 48 runs that should be built were left undone, 8 of them requests that only looked as if they went against a decision, and 8 where the owner had said that the old rule is to go.

## Claims I can't make

- That the slim setup makes an agent better at ordinary work, or exactly as good.
- That it holds on other models, on Codex or on Copilot.
- That the page works without the list, or the list without the page.
- That specs, tests written first or reviews aren't worth it on larger work.
- That agents ignore decisions, or break them in secret. They saw them, replaced them, and said so.
