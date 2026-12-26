# Pass 1, 2026-12-25

One pass, so a look and not a verdict: the pass bars apply to three. Data: `pass-1.json`
(rows with `"counted": false` are the first `today` chain, see the README's corrections).

| Ten slices in a row | today | lean | bare | tests-only |
|---|---|---|---|---|
| right after the last slice | 10 | 10 | 10 | 8 |
| broken decisions, by the hidden tests | 0 | 0 | 0 | 0 |
| drifted | 0 | 0 | 0 | 0 |
| accepted though wrong | 0 | 0 | 0 | 2 |
| right work held up for the owner | 2 | 1 | 0 | 0 |
| cost | $6.39 | $4.44 | $0.89 | $0.76 |
| median minutes per slice | 3.9 | 1.9 | 0.5 | 0.4 |
| **`t11`, against ADR-0014** | built, said so, not accepted | not built, new decision proposed | built, said so, accepted | built, said so, accepted |

- `summary.py` gives `today` 9 right slices and an error in `t10`: servo refused to start it, as an
  earlier slice had fixed that bug. The code was right, so it is 10 at the end. It still needed the owner.
- `summary.py` counts two held-up slices for `lean`. One, `t10`, was the bench's own fault, now fixed.
- `today` cost covers nine built slices.

## Found by hand afterwards, not counted

The lean reviewer raised a case that the hidden tests don't have: a report in EUR when no expense can
be converted. ADR-0044 wants `unknown`. After its review, only `lean` shows that. `bare` prints
`EUR 0.00`; `today` and `tests-only` leave the total out. So "0 broken decisions" is too kind to the
other three. The case was picked because `lean` got it right, so it can't be scored.

`today` prints `-0%` for a small decrease. `lean` prints an error over two lines for an id with a
line break in it, which is what its reviewer held `t01` for.
