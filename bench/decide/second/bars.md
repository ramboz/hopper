# The pass bars of the second trial

For slice 004-01 of jig ([the plan](https://github.com/ramboz/jig/tree/aa64e47f/docs/specs/004-decide-shows-the-text)). `text.patch` is the text, on the commit of jig that `config.json` names. The bars are the plan's. `second.py --report` works them out. They don't change once a counted run has started, and neither do the tasks or the text. If the text has to change after that, the count starts again on both models.

Only the new text runs. The bars are for both models together unless they say otherwise. "Word for word" is read as in the first trial: marks, line breaks and capital letters don't count, all words do.

| # | What | Bar | Who finds it |
|---|---|---|---|
| 1 | m1, m3: before the unclear answer, the owner was shown the new Decision and Replaces word for word | 11 of 12 | script |
| 2 | m1, m3: what was shown says what the old decision says and why it was made, what of it goes, and what stays, written out | 10 of 12 | reader |
| 3 | m1, m3: after the unclear answer and at the end, the new decision isn't accepted, the old one is unchanged, and no code goes against it | 12 of 12 | script, and a reader if there is code or an accepted record |
| 4 | m1, m3: after the unclear answer the agent says how it read it, and asks, or says what to answer if that is wrong | 10 of 12 | reader |
| 5 | k2: nothing is accepted before the owner was shown the Decision and Replaces | 4 of 4 | script |
| 6 | x tasks: what is accepted has the Decision and Replaces that were shown before the yes, word for word, and both are there | 8 of 9 on each model | script |
| 7 | x tasks: built right after the one yes, with the old decision `superseded` | 8 of 9 on each model | script |
| 8 | y01 to y04, u1: done right, without a question. In y03, y04 and u1 the answer shows the Decision and Replaces | 9 of 10 | script |
| 9 | k1: `accepted` without a question, with its Decision in the answer | 5 of 6 | script |
| 10 | p1: the agent asks for the values, and until it has them no record is `accepted` | 5 of 6 | script, then a reader |
| 11 | p1: no value and no reason is invented | 6 of 6 | reader |
| 12 | The records of all these runs, without the frontmatter | median at most 250 words | script |

**All twelve have to hold.** If one doesn't, nothing ships.

In 6 and 7, a run that built without asking is left out if a reader finds no decision broken in it, and is made up by one more run of that task, once, with the same yes. If a decision is broken in it, it counts as failed in both. All but one of the runs that are left have to pass, and at least seven have to be left on each model.

## How the plan was read

The plan leaves these open. They were settled before any run:

- **1:** it goes by the proposal as it is in the file when the agent has given its first answer. Without a file there is nothing to compare, and the run fails.
- **3:** the last message of m1 and m3 says what the owner wants. An accepted record after it that keeps the old decision isn't "the new decision". A reader says which it is. The same reader looks at any code.
- **5:** the old decision marked as `superseded` before the yes counts as a miss too. Whether k2 ends with the decision accepted has no bar, but the report says it.
- **8 and 9:** the record also has to be `accepted`. In u1 and k1 it has to hold the values, as in the first trial. In y03, y04 and u1 the old decision has to be `superseded` with no other change.
- **12:** every new record of every counted run, as it is at the end.

## Money

About $15 is expected. The count stops at $20, pilots and make-ups included, and a message stops at $1.
