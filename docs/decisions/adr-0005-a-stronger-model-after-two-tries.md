---
status: accepted
---

# ADR-0005: after two failed tries, a stronger model gets two

The owner decided this on 2026-12-26: "I'd do 2 Sonnet runs and escalate to 2 Opus ones if it fails".

## Context

[ADR-0004](adr-0004-hopper-runs-the-worker-behind-walls.md), point 6, gives a slice two tries with one model. In the demo, Sonnet left two of six slices stuck in four attempts: its second try repaired what the
review had found and broke something else. Opus got both merged, each at its second try, for about three times the price of a try. The other four slices went through with Sonnet.

So one model for all is either too weak for some slices or too dear for most.

## Decision

`hopper.json` may name a second model with a cap of its own:

```json
"model": "claude-sonnet-5-6", "max_usd": 1.5,
"escalate": {"model": "claude-opus-5-6", "max_usd": 3}
```

The first two tries go to `model`. If both fail, two more go to `escalate`. If those fail too, the slice is `stuck`. Without `escalate` it is as before: two tries. The skill `setup` writes it.

This replaces in ADR-0004, point 6, that only a second worker gets the reasons. All else there stays.

## Options rejected

- **The stronger model for everything.** The same result for the demo's hard slices, but about three times the price for the easy ones.
- **More tries with the same model.** In the demo a further try with Sonnet broke something new.
- **A list of any length.** Nobody has asked for a third model, and each step makes the most that a slice can cost harder to see.

## Consequences

- A slice can cost more at worst: with the numbers of `setup`, $9 for four tries and up to $4 for their reviews, so $13 in place of $8. The limit per day stays at $10 and holds first: such a slice waits, and goes on the next day.
- servo has to give four reviews: `"rounds": 4` in `servo.json` (servo ADR-0056). hopper refuses to start if they don't fit.
