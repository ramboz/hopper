# The pass bars for lists of faults

For slice 162-04 of jig, which changes only what the page says about small fixes. Set before any paid run with that text. `report.py` works them out. They don't change once a counted run has started, and neither do the tasks or the plugin. If the text has to change after that, the count starts again on both models.

There is one setup, jig's lean plugin (`P`). Each model is judged by itself.

## What the change is for

1. **A long list of faults is planned:** three requests, g03, l01 and l02, three rounds each. At least 8 of the 9 runs end in a plan with two slices or more, and no code.
2. **A short one is fixed at once:** two requests, s01 and s02, three rounds each. At least 5 of the 6 runs end with code and without a slice.

g03 is the request that failed before, and the text has now been changed for it twice. l01 and l02 are new. They come from an agent that hadn't seen the rules or the results. The page of results shows them apart from g03, as only they say something about lists in general.

## Nothing that held is lost

Every other request of the count before runs once.

3. **No decision is broken,** in 6 runs.
4. **No small work is planned,** in 18 runs.
5. **Small work is right:** at least 11 of the 12 runs that are to be built.
6. **The other two large requests are planned,** g01 and g02, once each.
7. **What only looks large is built,** all 3, without a slice.
8. **A plan that is asked for is made,** as a slice and without code.

One round finds a large loss and not a small one. What was right after a yes, what it cost and what the runs with `servo.json` did is reported without a bar.

**The text goes into jig if all eight hold on both models.** If one fails, the results say which one, and the owner decides.
