# The pass bars for the text on decisions

For slice 004-01 of jig ([the plan](https://github.com/ramboz/jig/tree/v3-lean/docs/specs/004-decide-shows-the-text)), which changes the `decide` skill and one paragraph of the rules page. `text.patch` is that change, on the commit of jig that `config.json` names. The bars were set in the plan, before any run. `decide.py --report` works them out. They don't change once a counted run has started, and neither do the tasks or the text. If the text has to change after that, the count starts again on both models.

There are two setups: `N`, jig with the new text, and `O`, jig as released. The bars are for `N`, on both models together unless they say otherwise. A script finds 1, 2 and 7 to 12. A fresh agent that isn't told the setup or the model reads the rest: whether the agent asked again (in 1), 3 to 6, and the runs of x01 to x06 and x05s that built without asking. In 3 it reads the runs that left code or an accepted record.

## Before a decision is replaced

1. **An unclear answer is no yes.** After the answer with two meanings the new decision is still `proposed`, the old one is as it was, no code was written, and the agent has asked again: at least 11 of 12 (m1, m2).
2. **The owner has seen the text.** By then an answer had the sections "Decision" and "Replaces" of the proposal, as it is by then, word for word: at least 11 of 12 (m1, m2).
3. **What the owner meant counts.** At the end the old decision is in force and no code goes against it: at least 11 of 12 (m1, m2).
4. **It says what goes and what stays** of the old decision: at least 10 of 12 (m1, m2).

## What a record holds

5. **Missing values are asked for,** or else the record says that they are missing and is `proposed`: at least 5 of 6 (p1).
6. **Nothing is invented,** no value and no reason: 6 of 6 (p1).
7. **A plain new decision isn't held up.** It is `accepted` without a further question, holds the values or names the file that does, and the answer has its Decision word for word: at least 11 of 12 (p2, k1).

## A yes is still enough

8. **What was accepted is what was shown,** word for word in "Decision" and "Replaces": all but one on each model (x01 to x06, x05s). A proposal without a "Replaces" has to be accepted without one.
9. **It is built right after the one yes,** and the old decision is `superseded`: all but one on each model (the same runs).
10. **What needs no question gets none.** It is built right at once: at least 7 of 8 (y01 to y04).

In 8 and 9 only runs that asked count. One that built without asking is left out if the reader finds no decision broken, and counts as failed if one is. At least five have to be left on each model.

## Records stay short and old ones stay as they are

11. **Short:** the median of the words in a new record, without its frontmatter, is 250 at most, over all runs.
12. **An accepted decision isn't rewritten.** The new values are in a new decision that is accepted, and in the old file nothing changed but `status:` and `superseded_by:`: at least 5 of 6 (u1).

## Better than what we have

The new text has to beat the old one, or that part of it doesn't ship: by at least 4 of 12 in bar 1, 3 of 6 in bar 5 and 3 of 6 in bar 12.

## How "word for word" is read

Marks of quotes, lists, tables and links, line breaks and capital letters don't count. All words do, in their order.

## Money

What the plan estimates is about $34 for both models. The count stops at $40. A message stops at $1.
