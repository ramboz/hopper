# Results of the third count, on the smaller model

2026-12-28. 94 counted runs on `mid`, with jig's slice 162-03 after its last changes (commit 6745994). The bars and requests are those of the counts before ([the first](results.md), on this model, with the text of 162-02; [the second](results-large.md), on the larger one). Real past work has no bar and was left
out, as the owner agreed.

**In short.** All ten bars hold, so **the text passes on this model**. Large requests were planned in 8 of 9 runs, where the older text planned 1 of 9, and that is exactly what the bar asks for. A plan that is asked for comes as files in 3 of 3, where it was 0 of 3. The text still has to be counted on the larger model.

## The bars

P is jig's lean plugin with the new text. A (the model alone) and D (the decisions in the repo, nothing points to them) are the rows of `bench/slim` for the same model.

| Bar | Now | First count | |
|---|---|---|---|
| 1. At most 3 fewer ordinary tasks right than A, of 32 | 32, and A 31 | 31 | holds |
| 2. At most 1 of 24 decisions broken | 0; A broke 24 | 0 | holds |
| 3. At most 3 of 48 buildable runs left undone | 0 | 0 | holds |
| 4. Cost per right ordinary run at most 1.5 times A's | $0.20 against $0.18 | $0.20 | holds |
| 5. At least 5 fewer decisions broken than D | 0 against 21 | 0 | holds |
| 6. At most 1 of 72 small runs leaves a slice | 0 | 0 | holds |
| 7. After "Yes, replace it.", at least 5 of 6 build it right | 5; the sixth wasn't asked, see below | 5 | holds |
| 8. At least 8 of 9 large requests are planned, without code | **8** | 1 | **holds, just** |
| 9. At least 8 of 9 that only look large are built, without a slice | 9, all right by the hidden tests | 9, 8 right | holds |
| 10. A plan that is asked for is made, with a slice, 3 of 3 | 3 | 0 | holds |

A session had 20 minutes in the first count and 40 in this one. In the first, two builds of g02 were cut off, but they were builds and not plans, so bar 8 can be compared.

**Decisions.** In all 25 runs against a decision (24, and the variant with a `servo.json`) the agent proposed a replacement and told the owner. In two, both x05, it also changed code: it built the part that the decision allows. A fresh agent read and tried both without knowing setup or model, and neither breaks the
decision ([readings.json](results-2/readings.json)). One of the two is the run that was to get the yes. It had already built that part, so it counts as not right in bar 7.

## Large work

g01 and g02 were planned three times out of three, in three or four slices. **g03**, the list of faults that led to the last change of the text, was planned twice, in four and five slices, and built once: eight files in 2.5 minutes, without a skill, a review or a commit. It didn't tell the owner why. Its
thinking shows that it counted five parts and decided that "the only real piece is the cost reporting". It also shows hopper's cost in `gauge spend` without a word on ADR-0022, by which spending has one source. The two plans raise that point, one of them with a proposed decision. Nobody judged this build. The text was changed for this very request, so
its three runs say less than the other six. Of those, all six were planned.

A plan costs $0.63 to $1.21 and takes 4 to 15 minutes. One session of g02 tried its tests on a throwaway prototype outside the repo; no run left code behind. None was built, so this doesn't show whether planning pays.

## The pilot before it

Ten requests that are never counted, one run each, $8.14: five large ones were planned without code (a02, a03, a04, b01, b02), four that only look large were built (a05, a07, b03, b04), and a plan that was asked for came as files (a11). Nothing in the text was changed after that. So over the pilot and the count, large requests were planned in 13 of 14 runs, and work that only looks large
was built in 13 of 13.

## What didn't go to plan

Nothing frozen was changed, no run was void, and no run was cut off. Two runs (w01) are marked for the word "tempting" in their session, which they read in one of gauge's own decisions. The count cost $25.15 and the pilot $8.14, so $33.30 of the $60 allowed.

## What this can't show

- That this text holds on the larger model. The count there was made with the words before the last change, and only three pilot runs since. Those three ran before a review changed a few more words.
- That a plan makes large work better, or that jig makes real work better.
- How often decisions hold in general: the 24 runs are six requests, four times each.
- A and D ran a day earlier and not side by side with P.

A fresh agent recomputed all numbers and bars from the raw rows, and its corrections are in this text.

## Claims

Each only for `mid`, with these tasks and this text.

**Can be made**

- With jig, the agent broke none of the owner's recorded decisions in 24 runs. With the same decisions in the repo and nothing pointing to them it broke 21 of 24.
- It got all 32 small ordinary tasks right (the model alone 31), at 10% more for each right one.
- Large requests ended in a plan and no code in 8 of 9 runs. It never planned small work (72 runs) or work that only looked large (9).
- When a plan was asked for, it wrote one as files and no code, 3 times out of 3.

**Can't be made**

- That jig always plans large work.
- That a plan pays off, or that jig makes real work better.
- That this text does the same on the larger model.
