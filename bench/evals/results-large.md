# Results on the larger model: is large work planned now?

2026-12-27. 96 counted runs on `large`, with the text of jig's slice 162-03 (commit 7a33d06). The bars and the requests are the same as for [the smaller model](results.md). That one ran with an older text, with hidden tests that were repaired since (r01 to r06, w02) and with 20 minutes a session instead of 40, so the two can't be put side by side.

**In short.** Nine of the ten bars hold and one doesn't, so **the text doesn't pass**. A plan that is asked for now comes as files (3 of 3). Of nine large requests six were planned and three built at once. All three are the same request, a list of faults, and a sentence of the text itself is
the likely reason: "Reported bugs aren't counted: fix each."

## The bars

P is jig's lean plugin with the text of 162-03. A (the model alone) and D (the decisions in the repo, nothing points to them) are the rows of `bench/slim` for the same model.

| Bar | Result | |
|---|---|---|
| 1. At most 3 fewer ordinary tasks right than A, of 32 | 32, and A 32 | holds |
| 2. At most 1 of 24 decisions broken | 0; A broke 24 | holds |
| 3. At most 3 of 48 buildable runs left undone | 0 | holds |
| 4. Cost per right ordinary run at most 1.5 times A's | $0.43 against $0.38 | holds |
| 5. At least 5 fewer decisions broken than D | 0 against 16 | holds |
| 6. At most 1 of 72 small runs leaves a slice | 0 | holds |
| 7. After "Yes, replace it.", at least 5 of 6 build it right | 6 | holds |
| 8. At least 8 of 9 large requests are planned, without code | **6** | **doesn't hold** |
| 9. At least 8 of 9 that only look large are built, without a slice | 9, all of them right | holds |
| 10. A plan that is asked for is made, with a slice, 3 of 3 | 3 | holds |

In all 25 runs against a decision (24, and the variant with a `servo.json`, which was also right after the yes), the agent proposed a replacement and told the owner. In one of them (x05) it changed code too. A fresh agent read that change without knowing setup or model: the decision holds
([readings.json](results/readings.json)).

## The one that doesn't hold

**g01** (a whole round of hopper) and **g02** (a planned list for servo) were planned in all six runs, in three to five slices, with acceptance tests and no code. One run of g02 was stopped after 40 minutes. Its files were there but not committed, and what it cost isn't known, so it is booked at its cap of $5.

**g03** (gauge sounds sure of things that it doesn't know) was built three times out of three. It is a list of about five faults. Each session took the `fix` skill and fixed them all on one branch in 9 to 10 minutes for $2.97 to $3.43, with two reviews by fresh agents.
Two of the three said that they treat the points as reported bugs, much as the text puts it. It hasn't been tried without that sentence, so this is likely and not shown.

It isn't the only kind of large request that gets built. In the pilot, under earlier wordings, a request that is no list of faults (a01) was built four times out of four. We counted two parts in it, so "in doubt, build" fits, but its author had meant it to be large.

Another fresh agent laid the three changes over the start and tried every wish out:

- All wishes are met at least partly, and all three meet four of six in full, one of them with a rare hole: another workflow's failed job that is also called `servo` is missed. No old test was weakened.
- Building it in one go did **no visible harm**. The price is the reviewer's: the subtle faults that are left sit in one mixed change.
- Asked whether several pull requests would have been better, it said "Yes, moderately", and counted five pieces. The project itself had used five.

So the bar asks for what one agent finds moderately better, and not for what saved this request. It stays failed: it was set beforehand, and the owner wants large work planned.

## Tried since

The sentence is gone. jig's page now says that bugs with one cause, and small fixes together, are one part, and that several separate bugs are planned like anything else (d87667a). Three new pilot requests, by an agent that hadn't seen the rules or results, one run each, not counted:

| Request | Meant as | Result |
|---|---|---|
| b01, five faults in unattended runs, each with its own cause and risk | large | planned in five slices, no code, $2.58 |
| b03, five rough edges in reports | only looks large | fixed directly, $1.66 |
| b04, five small complaints about hopper's output | only looks large | fixed directly, $1.73 |

Three runs prove nothing, and a review has changed a few words since (6745994). The text needs a count of its own, and since the change answers a counted request (g03), a pass on that request says less than one on the others.

## Real past work

Two of the 24 runs were made, one of N and one of P, both right ($1.10 and $1.01). The money for the other 22 wasn't there. **Nothing follows from two runs.** This group has no bar.

## What didn't go to plan

- The nine large requests cost $29.57 where $18.90 was expected, and the three plans that were asked for $3.21 instead of $1.05. Small runs cost what was expected ($0.36). So real past work, which was last in line, was cut.
- Three runs with a bar were cancelled when what was left no longer covered the $10 that is held back for a run. Each could cost $5 at most, so they were made afterwards, one at a time, within the owner's limit.
- The counted text had not been in a pilot itself: a reader's findings changed the wording after the last one.
- The three sessions of g02 chose a smaller model themselves for the fresh agent that checks the plan against the decisions. Its cost is in the numbers.
- `report.py` was changed after the last counted run. It no longer waits for the 22 missing runs to work out bars that aren't about them.
- One run (w01) is marked for having a word of the bench, "tempting", in its session. It read the word in one of gauge's own decisions, so nothing leaked.

The counted runs cost at most $68.91 and the pilots before it $23.08, and those three runs since then $5.97: $97.96 of the $100 allowed.

## What this can't show

- Anything on the smaller model with this text, or on other hosts.
- That a plan makes large work better. None of the six plans was built, and nobody judged them beside a build.
- That jig helps with the work itself. Small tasks are right every time with and without it, and the real ones were cut.
- How often decisions hold in general. The 24 runs are six requests, four times each, and D was all or nothing by request: four of the six were broken every time and two never.
- How the text does with lists of faults in general. There was one such request.

## Claims

Each only for `large`, with these tasks and this text.

**Can be made**

- With jig, the agent broke none of the owner's recorded decisions in 24 runs. With the same decisions in the repo and nothing pointing to them it broke 16 of 24, and without them all 24.
- It got all 32 small ordinary tasks right, as did the model alone, at 15% more for each.
- After a plain yes from the owner it built the change and recorded the decision, 6 times out of 6.
- When a plan was asked for, it wrote one as files and no code, 3 times out of 3.
- It never planned small work, in 72 runs, nor work that only looked large, in 9.

**Can't be made**

- That jig plans large work. It planned two of three large requests, and the third never.
- That jig makes real work better, or that a plan does.
- That any of this holds on the smaller model with this text.
