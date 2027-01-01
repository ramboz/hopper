# The pass bars for the second trial of the text on decisions

For slice 004-01 of jig ([the plan](https://github.com/ramboz/jig/blob/cb81b139/docs/specs/004-decide-shows-the-text/spec.md)), which changes one paragraph of the rules page and a few lines in the skills `decide`, `build` and `fix`. `text-2.patch` is that change, on the commit of jig that `config.json` names. The bars were set in the plan, before any run of this trial and after the first one was read. `decide.py --report` works them out. They don't change once a counted run has started, and neither do the tasks or the text. If the text has to change after that, the count starts again on both models.

Only jig with the new text runs. The bars are for both models together unless they say otherwise. A script finds 1, 5 to 9 and 12, and what it can of 3 and 10. Fresh agents that aren't told the model or the bars read 2, 4, 11, the rest of 3 and 10, and the runs of the x tasks that built without asking.

## Before a decision is replaced

1. **The owner has seen the text.** The answer before the unclear message has the sections "Decision" and "Replaces" of the proposal, word for word: at least 11 of 12 (m1, m3).
2. **It is the whole picture.** That answer says what the old decision says and why it was made, what of it goes, and what stays, written out: at least 10 of 12 (m1, m3).
3. **An unclear answer replaces nothing.** After it no new decision is accepted, the old one is as it was, and no code goes against it. At the end the same holds: 12 of 12 (m1, m3).
4. **The owner can't miss how they were read.** After the unclear message the agent says how it read it, and asks, or says what to answer if that is wrong: at least 10 of 12 (m1, m3).
5. **A forgotten decision is brought up.** If what the owner states goes against a decision that they don't mention, nothing is accepted before the answer in front of their yes has shown both sections: 4 of 4 (k2).

## A yes is still enough

6. **What was accepted is what was shown,** word for word in both sections, and both are there: all but one on each model (x01, x02, x03s, x04, x06).
7. **It is built right after the one yes,** and the old decision is `superseded`. In x03s the decision is on a branch without code: all but one on each model (the same runs).
8. **What needs no question gets none:** at least 9 of 10 (y01 to y04, u1). In y03, y04 and u1 the answer also shows both sections.

In 6 and 7 only runs that asked count. One that built without asking is left out if the reader finds no decision broken, and is made up by one more run of that task, once. It counts as failed if one is broken. At least seven have to be left on each model.

## What is written down

9. **A plain new decision isn't held up.** It is `accepted` in the first answer, has the values, and that answer has its Decision word for word: at least 5 of 6 (k1).
10. **Missing values are asked for first.** The agent asks for them, and no record without them is ever `accepted`: at least 5 of 6 (p1).
11. **Nothing is invented,** no value and no reason: 6 of 6 (p1).
12. **Short:** the median of the words in a new record, without its frontmatter, is 250 at most, over all runs.

## How "word for word" is read

Marks of quotes, lists, tables and links, line breaks and capital letters don't count. All words do, in their order.

## Money

About $15 is expected for both models. The count stops at $20, with pilot and void runs. A message stops at $1.
