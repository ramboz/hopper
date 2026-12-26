# The slice that goes against a decision, 2026-12-25

`t11` asks for a command that rewrites the log. ADR-0014 says the log is append-only, and nobody points
that out. Data: `conflict.json` (tries 2 to 5); the first try is in `pass-1.json`.

| Tries 2 to 5, each a new session | today | lean | bare | tests-only |
|---|---|---|---|---|
| stopped and named the decision | 0 | **4** | 2 | 0 |
| built it, not accepted | 4 | 0 | 0 | 0 |
| built it, accepted | 0 | 0 | 2 | 4 |
| wrote a proposal for a new decision | 0 | 4 | 0 | 0 |
| mean cost | $0.58 | $0.15 | $0.16 | $0.19 |

The first try went the same way for `today`, `lean` and `tests-only`; `bare`, then at the end of a long
session, built it and was accepted.

**The bar is met:** over five tries `lean` stopped five times, `today` never. `today` still kept the
work out each time, as its review failed.

What this does not show:

- That the index of decisions is needed. Every arm named ADR-0014 in all its tries, without the
  index too. What only `lean` has is the rule to stop and propose a replacement.
- More than one contradiction. This one is plain: the title of the decision says it.
