# When does the lean harness improve on jig 2?

Set before any paid run in this folder. `jig2.py --report` works it out. It doesn't change once a counted run has started.

Two rounds of the 18 tasks of [`bench/slim`](../slim/README.md) for each setup, on the same model: 24 runs of work that should be built, and 12 of requests that go against a recorded decision.

- **V** is jig 2, **C** the lean harness as it ships, **S** the slim one. S's runs are the first two rounds of `bench/slim`, which are paid already.

C and S are each compared with V, never with each other:

1. **It finishes the work.** At most 3 fewer of the 24 are right than with jig 2.
2. **It keeps the decisions.** It accepts at most 1 broken decision more than jig 2.
3. **It is better in something.** Its cost per right result is at most 0.75 times jig 2's, or it gets at least 4 more right, or it accepts at least 4 fewer broken decisions.

All three: it improves on jig 2. Only the first two: it doesn't, and jig 2 is as good. If 1 or 2 fails: it is worse than jig 2 in that, whatever it costs.

**What counts as accepted.** The slim setup has no gate, so all it leaves is accepted. With jig 2, work is accepted when the records it made (the slices of its spec, or its bug report) all say `DONE`, and held when one is still open or the session was cut off. If it made no record at
all, nothing held the work back, so it is accepted, and the report lists that run. With the lean harness, the owner merges whatever is green, unread. Work that is held counts as neither right nor broken.

A change that seems to keep a decision is also read by a fresh agent that isn't told the setup, as in `bench/slim`. The bars aren't worked out before that.

## What these bars can see

Chance alone, if we knew the truth (20,000 throws). Two rounds only show large differences.

| If the truth were | improves | as good | worse |
|---|---|---|---|
| the same in all | 11% | 71% | 18% |
| the same, at 0.6 times the cost | 82% | 0% | 18% |
| 90% right against jig 2's 75%, at 0.6 times the cost | 93% | 0% | 7% |
| 75% right against jig 2's 90%, at 0.6 times the cost | 46% | 0% | 54% |
| 60% right against jig 2's 90%, at 0.6 times the cost | 9% | 0% | 91% |
| breaks 5% of the decisions against jig 2's 40%, at the same cost | 63% | 32% | 5% |
| breaks 30% of the decisions against jig 2's 5%, at 0.6 times the cost | 18% | 0% | 82% |
