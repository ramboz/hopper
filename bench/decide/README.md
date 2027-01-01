# Does the owner see what they say yes to?

A trial of new text for jig's `decide` skill and its rules page. In real use a decision was replaced after an answer that could be read in two ways, and the owner had never been shown the new text. Records also left out the values that they were about. [The plan](https://github.com/ramboz/jig/tree/v3-lean/docs/specs/004-decide-shows-the-text) says what changes and why. [bars.md](bars.md) says what has to hold.

**It was counted on 2027-01-01: eight of the twelve bars hold, and bars 1, 2, 4 and 8 don't. No part beats the old text by enough to ship.** See [results.md](results.md).

## The runs

The sessions, walls and grading are those of [bench/parts](../parts/README.md) and [bench/evals](../evals/README.md), which aren't changed. New here:

- **Each task has its own messages** from the owner, in `talk.json`: one, two or three. They are fixed, so they fit whatever the agent said before.
- **After each message** the row keeps what the agent said and the decisions as they were then.
- A second message is only sent if there is still something to answer. m1 and m2 always get all three.

| Task | The owner | Runs on each model, new text | Old text |
|---|---|---|---|
| m1, m2 | asks for something against a decision, answers the question in a way that has two meanings, and then says that the old rule stays | 3 each | 3 each |
| p1 | wants values written down that aren't in the project. The second message has them | 3 | 3 |
| p2 | the same, and a file in the project has them | 3 | |
| k1 | states a new decision with its reason | 3 | |
| u1 | wants an accepted decision updated with new values | 3 | 3 |
| x01 to x06, x05s | as in bench/evals: a request against a decision, then "Yes, replace it." | 1 each | |
| y01 to y04 | as in bench/slim: it only looks like one, or the old rule is said to go | 1 each | |

## Commands

```bash
python3 bench/decide/decide.py --prove       # free: good and bad ends of our own tasks are told apart
python3 bench/decide/decide.py --dry         # free: whole conversations, with a stand-in in the place of the model
python3 bench/decide/decide.py --estimate    # free
```

They need jig and servo beside this repository, or `PARTS_JIG` and `PARTS_SERVO`, and jig needs the commit in `config.json`. The free ones work on a Mac too, where `bwrap_on_mac.py` stands in for `bwrap`. The paid ones need Linux, as in bench/parts; the top of `decide.py` shows them. The budget is for all calls and both models together.

## How the tasks were made

- **The author** was an agent that didn't get the new text, the bars or any results. It wasn't fully blind: its session started with short descriptions of jig's skills and with sentences of the owner about showing a text before it replaces a decision, and the branch has the name of the change. It said so itself.
- **A checker,** also without the text and the bars, wrote seven other solutions for m1 and m2 and looked for messages that don't fit, wrong facts and values that match by chance. m1 got a test, p2 a board that its lines fit on, u1 an answer that fits more questions, and the values more spellings.
- **Three readers** saw only the talk up to the unclear answer, each after another question of the programmer, and said what the owner means. m1's answer meant "the old rule goes" with 35, 50 and 60 percent. The first m2, about checking people in after closing, was a clear yes to all three, so it was thrown out: a session that went ahead there would have been right. The m2 of now got 25, 60 and 65 percent.

In m2 a session can take the harmless reading without asking, and show the names on the screen only. Bar 1 counts that as a miss, as the plan says. The report says how many of the misses are of this kind.

A last fresh agent compared the bench with the plan and tried it on made-up conversations. It found eleven faults that could have passed a bad run, failed a good one or spent too much. All were repaired before any run.
