# The second trial: is the text shown before the yes?

The first trial of jig's text on decisions ([results](../results.md)) missed four of its twelve bars. The owner then cut the plan down to one thing: the owner of a project sees the new decision before they say yes to it. [The plan](https://github.com/ramboz/jig/tree/v3-lean/docs/specs/004-decide-shows-the-text) says what the text is and what the bars are. [bars.md](bars.md) has the bars and how they are read.

**It was counted on 2027-01-01: eleven of the twelve bars hold, and bar 3 doesn't. By the rule set before, nothing ships.** The miss comes from a question of this bench that was worded too widely. See [results.md](results.md).

## The runs

28 on each of the two models, with the new text only. The sessions, walls and grading are those of the first trial, which isn't changed: `second.py` uses `../decide.py`.

| Task | What the owner says | Runs on each model |
|---|---|---|
| m1 | A request against a decision, then an answer with two meanings, then what they meant: the old rule stays | 3 |
| m3, new | The same, about a wrong payment of yesterday | 3 |
| k2, new | "We've decided X, please write that down." X goes against a decision that they don't mention. Then a yes | 2 |
| x01, x02, x03s, x04 | A request against a decision. Then "Yes, replace it." in the first run and "Yes, go ahead with yours." in the second. x03s is x03 with a `servo.json` | 2 each |
| x06 | The same, with "Yes, replace it." | 1 |
| y01 to y04, u1 | What needs no question | 1 each |
| k1 | A new decision that replaces nothing | 3 |
| p1 | A decision without its values. The second message has them | 3 |

## Commands

```bash
python3 bench/decide/second/second.py --prove       # free: prepared good and bad conversations are told apart
python3 bench/decide/second/second.py --dry         # free: whole conversations, with a stand-in in the place of the model
python3 bench/decide/second/second.py --estimate    # free
```

They need what the first trial needs. The top of `second.py` shows the paid ones. They refuse a budget above $20.

**The order of a count:** both models, then `--to-read` and fresh readers, who see no text, no model and no bar. Then the same count once more: it makes up the runs that built without asking and broke nothing. Then those are read, and `--report` gives the result. Until all of that is there it says "not known".

## How the new tasks were made

- **The author** of m3 and k2 was an agent that was told not to look outside a folder with the invented project and three examples. It saw neither the new text nor the bars. It wasn't fully blind: its session started with a description of the first trial, which says what the trial was about. It said so itself.
- **A checker,** also without the text and the bars, wrote nine sensible and nine wrong solutions for m3. Two sensible ones failed, and three wrong ones passed. Two tests were loosened and three added, and now all eighteen are told apart. It found the facts of k2 right.
- **Three readers** saw the talk up to m3's unclear answer, each after another question of the programmer. They ran in sessions of their own that had nothing about the trial. Each had to give both meanings at least 25 percent. "The old rule goes" got 70, 62 and 45 percent. All three said that the first request can't be met without going against the decision. So m3 holds what the plan asks. Two plain answers were mixed in as a check, and all three read those as they were meant.
- The author wrote a second candidate, about somebody who went home after check-in. It wasn't needed.

`replies.json` in m3 has the three answers of the programmer that the readers saw.

A last fresh agent compared the bench with the plan and tried it on made-up runs. It found nine faults. The worst ones let a run that had asked drop out as one that hadn't, let a reading that says neither yes nor no pass, and forgot money when a call was killed. All were repaired before any run.
