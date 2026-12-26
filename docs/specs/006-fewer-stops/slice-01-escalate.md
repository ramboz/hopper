---
status: ready
---

# 006-01: Two more tries with a stronger model

By [ADR-0005](../../decisions/adr-0005-a-stronger-model-after-two-tries.md). It changes criterion 4 of [004-03](../004-unattended-run/slice-03-checked.md).

## Acceptance Criteria

1. `hopper.json` may have `escalate`, an object with `model` and `max_usd`, both needed and nothing else, by the same rules as the two at the top. What is wrong with it is said by name. Without it, all is as before.
2. With it, tries 1 and 2 use `model` and `max_usd`, tries 3 and 4 use those of `escalate`: in the command that starts the worker, in what is kept free of the day's limit, and in what a try without a known cost counts as.
3. After the fourth failed try there is no fifth. The slice is `stuck`, and the comment says how many tries failed and with which models. Without `escalate` that is after the second.
4. A third try starts where a second one would: from the branch if something was pushed, else from main. Its prompt has the reasons of every earlier try, each with its number, the last one first, within the length that reasons have
   today. It says that others have failed here and that it may drop their approach and do it another way.
5. hopper starts nothing, and says what to change, if `escalate`'s `max_usd` is above `max_usd_per_day`, or if main's `servo.json` has a review whose `rounds` (2 without the key) are fewer than the tries that a slice can get.
6. The model of a try is in the log's `start` line, in what hopper prints when the try starts, and in the text of the pull request.
7. `escalate` is read from main when a try starts. A slice that waits after its second failed try gets the other two if it is there by then. One that is `stuck` stays so.
8. A hopper that is killed during a third or fourth try goes on as after a kill today, and the try counts.
9. The skill `setup` writes `claude-sonnet-5-6` with 1.5, `escalate` with `claude-opus-5-6` and 3, and `rounds: 4` for the review, and says what a slice can cost at most. prove.py refuses what 5 refuses.
