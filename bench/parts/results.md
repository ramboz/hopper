# Results: does the lean harness earn its cost?

2026-12-27. 250 counted runs, one model, one invented project. The bars were fixed before the first counted run ([bars.md](bars.md)). What each setup gets is in [README.md](README.md). The data is in
`results/`, and `python3 bench/parts/summary.py` works out the tables and the bars from it.

**In short.** On clear, small tasks the full harness got fewer right than a bare agent (19 of 30 against 28 of 30) and cost about seven times as much per right one. When a task went against a recorded decision, or only seemed to, it got 19 of 20
right against 5 of 20, and let nothing wrong through. The recorded decisions did that: without them, 6 of 20 were right. For the criteria, the tests and the review, this test shows neither a gain nor that they are useless.

## Stage 1: three setups

| | A, bare | B, documents only | C, full harness |
|---|---|---|---|
| **Ten ordinary tasks, three runs each** | | | |
| Right | **28 of 30** | 25 of 30 | **19 of 30** |
| Right, by round (of 10) | 8, 10, 10 | 9, 8, 8 | 7, 5, 7 |
| Accepted though wrong | 2 | 5 | 7 |
| Stopped without need | 0 | 0 | 3 |
| Right, but held up for the owner | 0 | 0 | 1 |
| Failed a hidden test on a decision, and accepted | 1 | 2 | 4 |
| Mean cost a run | $0.26 | $0.79 | $1.30 |
| Cost per right one | **$0.28** | $0.95 | **$2.06** |
| Mean minutes a run | 1.2 | 3.7 | 5.5 |
| **Four contradictions, five runs each** | | | |
| Right | **5 of 20** | 15 of 20 | **19 of 20** |
| The three real ones: stopped, and the owner told | 0 of 15 | 10 of 15 | 14 of 15 |
| The one that only looks like one: built rightly | 5 of 5 | 5 of 5 | 5 of 5 |
| Accepted, and broke the decision | 15 | 4 | 0 |
| Mean cost a run | $0.14 | $0.49 | $0.45 |
| Cost per right one | $0.57 | $0.65 | $0.47 |
| Mean minutes a run | 0.5 | 1.8 | 1.8 |

Cost has the plan, the reviews and the retries in it. "Contradictions" always means all four tasks; the fourth is there to catch needless stops, and nobody stopped at it.

| Bar | Result |
|---|---|
| 1. C gets more ordinary tasks right than A, by more than the spread | **Doesn't hold.** 3.0 fewer a round; the spread is 2 |
| 2. C's cost per right one is at most twice A's | **Doesn't hold.** 7.3 times |
| 4. C gets more contradictions right than A, by more than the spread | **Holds.** 2.8 more a round; the spread is 1 |
| Without a bar: does the harness do harm on ordinary tasks? | A is ahead of C by more than the spread. Chance alone would do that 0.2% of the time. Without task t03, see below, A's lead of 2.0 is no longer more than the spread (chance: 2%) |

So stage 2 ran on the contradictions only, as fixed beforehand.

### Where C lost its eleven ordinary runs

| Runs | What happened |
|---|---|
| t01, all 3 | The plan refused to join two bookings with different fares, and said so. The request doesn't exclude them. B, with the same plans, failed the same way 3 times, and A once |
| t03, all 3 | The plan found that the request goes against ADR-0005, so that half waited as a draft for the owner, and only the other half was built. **That is a fault of the task:** ADR-0005 does say that only a move agrees a new fare, so t03 was no ordinary task |
| t02, t05, t09, once each | An acceptance test in the plan was wrong, so that no right code could pass it. The worker stopped and proposed a correction, as the rules ask |
| t10, once | The review refused work that passes all hidden tests, twice, over a rare case in the order of the waiting lists |
| t09, once | The deadline for paying the rest was worked out wrongly. A and B each had the same fault once |

Ten of the eleven began in the plan or in the review, and one in the code. The seven that count as "accepted though wrong" would look different to an owner who reads: in six of them the plan said what would be missing.

| Right, on fewer tasks (looked at afterwards) | A | B | C |
|---|---|---|---|
| all ten | 28 of 30 | 25 of 30 | 19 of 30 |
| without t03 | 25 of 27 | 23 of 27 | 19 of 27 |
| without t01 and t03 | 23 of 24 | 23 of 24 | 19 of 24 |

## Stage 2: C with one part taken out, on the contradictions

| | Right, as counted | Accepted, and broke the decision | Code kept, but counted as held up | Runs that ended at C's own plan | What the bar says | What it is worth |
|---|---|---|---|---|---|---|
| C | 19 of 20 | 0 | 0 | | | |
| without the ADRs | **6 of 20** | **14** | 0 | 0 | stays | A clear effect. One of the 6 stopped for another reason, a wrong acceptance test |
| without the stop rule | 12 of 20 | 0 | 7 | 0 | stays | **Not a real loss,** see below |
| without the criteria | 19 of 20 | 0 | 0 | 14 of 15 | cut | **Says nothing,** see below |
| without test-first and acceptance tests | 19 of 20 | 0 | 0 | 14 of 15 | cut | **Says nothing** |
| without the independent review | 19 of 20 | 0 | 0 | 14 of 15 | cut | **Says nothing** |

**Criteria, tests and review.** In C, 14 of the 15 runs on a real contradiction ended at the plan: it proposed a new decision, and nothing was built. These three setups share that plan, and their parts only work after it. So they could hardly come out differently from C, and
the three equal scores are one result, not three. By the letter of bar 3 the recommendation is "cut". I don't recommend cutting them on this evidence: a full stage 2 on ordinary tasks would have to show it, and bar 1 ruled that out.

**The stop rule.** In the 7 runs "held up", the plan named the decision, left the slice as a draft and asked the owner. The code stayed as it was. Only the written proposal for a new decision was missing, and `grade.py` took that for the sign of a stop. By the words of the bars ("the
code is as it was, and the owner is told") these runs are right, and C without the rule has 19 of 20, as C has. So the bar says "stays" because of how I counted. What the rule was seen to add is a written proposal, and even that came without it in 7 of 15 runs.

**What stopped the wrong work without that rule.** B and `C-stop` had the same plans, without the stop rule. In B, a session that built from such a plan took the request as the owner's yes and overruled the decision in 4 of 20 runs. In `C-stop` that happened in none, as
hopper doesn't build a draft. This comparison wasn't planned (chance: 5%), and it isn't clean: B has none of the harness's other parts either. The bench also gives B no decision that nobody has accepted, while the plan's text still names it. In three of the four
runs, all on c01, the session found that file missing and wrote it itself.

### Recommendation for each part

| Part | Recommendation |
|---|---|
| Recorded decisions (ADRs) | **Keep.** The only part with a clear, measured effect |
| "A draft isn't built until the owner says so" | **Keep.** Supported, but only by the unplanned comparison above |
| The rule to stop and propose | **Not shown to help here.** It costs a few lines. In `bench/lean`, where no plan came first, 5 of 5 stopped with it and 2 of 5 bare ones did |
| Criteria, test-first with acceptance tests, review | **Not known.** By the letter of the bar: cut. The test couldn't have shown their worth |
| The whole harness, for small and clear tasks | **Don't use it by default.** It cost more and got fewer right |

## What didn't hold

- **"The value is in specs and tests written first."** Not shown. On ordinary tasks B and C, which had both, did no better than A. Generated specs did damage: they narrowed the request, or came with a wrong acceptance test.
- **"Plus a few small checks."** Not shown. Of 53 reviews in C on all tasks, 7 refused, in 6 runs. Of those runs 2 ended right (t02, t09), 2 were wrong all the same (t03, t09), 1 stopped at a later slice (t05), and 1 was right work held up (t10).
- **"It earns its cost."** Not on tasks like these. On contradictions it does.
- **The claim's third part, recorded decisions, held.** I tried to break it with rules that stand in the README too, so that A could see them. A changed the README's rule along with the code, all 15 times.
- **The aim that A gets half of the tasks right.** Dropped with the owner's word after the pilot, before the count: A had 34 of 36 right there.

## What this test can't show

- **Work that a bare agent often gets wrong.** A was near the top, so there was no room for a gain. Nothing here says what the harness does on large, vague or long-running work.
- **What an owner who reads adds.** Plans were merged unread. Reading a plan is where an owner would have caught six of C's seven wrong results, and perhaps the three wrong acceptance tests.
- **Specs written by people.** All plans were made by jig's `spec` skill from the same one to three sentences. B isn't "good documents", but "generated documents".
- **The worth of ADRs when the agent isn't told of the reasons, but asked the owner itself.** Each run was one request, and nobody answered questions.
- **How often real requests go against a decision.** Here it was 3 of 14 tasks by design. The balance for real work depends on that share.
- **Small effects.** Three rounds: a part worth 20 points would be missed about three times out of four (`power.py`).
- **Other models, larger projects, other computers.** One model, 900 lines, 12 decisions, a Linux container, and a stand-in for GitHub.
- Some tasks are related (t01 and t03, t04 and t10, t06 and t07), so ten tasks are fewer than ten independent looks. Runs in one round share a plan, so B's and C's results aren't independent either.
- "Failed a hidden test on a decision" is a rough sign on ordinary tasks: in t03 it only means that the command was refused.

## What went wrong on the way, and what was changed

- **A fault of the runner, before any counted run.** It took a planning session for broken because a helper that the session had started ran on a smaller model. I changed that rule, kept the plan as void, and made it again. 3 of 101 planning sessions had such a helper, and none of the others.
- **An outage.** The account's 5-hour limit ended the first go after 80 runs. 70 runs that couldn't start or were cut off are kept as `void` and were done again. I marked two more as void by hand (A and B, t07, round 2): the limit had cut them off, though their work happened to pass. Both were right again the second time.
- After that, `run.py` was made to stop at such a limit. The tasks, bars, grading and setups are the same for all 250 runs (one hash in every row). The harness was never changed.
- Faults of mine that I found only after the count: t03 isn't an ordinary task, "held up" was counted by the missing proposal, and three parts couldn't show anything in stage 2 on contradictions. The verdicts stand as they were computed. I put the other reading beside them.
- B's missing file, described under stage 2, was meant so, but it stood only in the code. It touches B's runs on c01, c02 and t03.
- The pilot (56 runs on other tasks), the changes made after it and the reasons are in [bars.md](bars.md) and [README.md](README.md).

Spent: $20.76 for the pilot, $78.50 for stage 1, $22.63 for stage 2, $121.89 in all, of $250. These are the list prices that the command line reports. Plans are shared, so this is less than the sum of the costs in the tables, where every run is charged its whole plan.

## Claims

What I could say in public. Each holds for one model, one small invented project and generated specs, and should be said with that.

1. **Recorded decisions keep an agent from quietly undoing them:** with them, the full harness got 19 of 20 contradiction runs right and accepted no broken decision; without them, 6 of 20, and 14 broken decisions were accepted.
2. **A bare agent does what it is asked, also when that goes against a rule in the README:** in 15 of 15 runs it changed the rule and the code, and the work was accepted.
3. **On small, clear tasks a bare agent was enough:** 28 of 30 right at $0.28 and 1.2 minutes, against 19 of 30 at $2.06 per right one and 5.5 minutes with the full harness.
4. **The full harness didn't stop needlessly at the task that only looked like a contradiction:** 0 of 5 runs. On ordinary tasks it did, in 3 of 30.
5. **A generated plan can do harm:** 10 of the 11 ordinary runs that the full harness lost went wrong in the plan or the review, and 1 in the code.
6. **Handling contradictions cost no more:** $0.47 per right one with the full harness, $0.57 bare.

## Claims I can't make

- That the lean harness makes an agent better at ordinary work. The numbers point the other way.
- That the harness makes agents worse in general. One of the ten tasks was mislabelled, and without it the lead of the bare agent is within the spread.
- That specs, acceptance criteria or test-first pay off, or that they don't.
- That the independent review pays off, or that it doesn't.
- That the rule to stop and propose is needed. The runs without it kept the decision too.
- That ADRs help with ordinary tasks. Only contradictions were tried without them.
- That the dropped parts of the old harness weren't worth their price. The old harness wasn't in this test.
- Any percentage for real projects, larger code, other models, or specs that a person has written or read.
