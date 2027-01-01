---
status: ready
---

# Spec 012: Copilot as a worker

## Why

The owner wants hopper to build with GitHub Copilot CLI too, not only with Claude Code. [ADR-0010](../../decisions/adr-0010-a-worker-may-be-copilot.md) says how: in walls that hopper makes itself, as Copilot's own aren't enough.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [A worker may be Copilot](slice-01-copilot-worker.md) | ADR-0010 |

It is one slice. A Copilot worker without its walls must not exist, the walls alone are of no use to anybody, and ADR-0010 wants the attempts in `bench/walls/` to pass before a project can turn it on.

## Who builds it

A session on a Mac, not a worker of hopper: macOS starts no sandbox inside another, so a worker can't try the walls. **From the moment this plan is merged until the slice is, nobody should start `hopper run` here:** it would take the slice, and pay for a worker that can't build it.

## Size

`hopper/` has 1,650 lines since pull request 75, and ADR-0010 allows 1,850. A version that was made only to try the tests, and isn't kept, took 198. That leaves 2, so the builder has to save lines elsewhere or ask the owner for a higher limit, in a decision of its own. The slice changes the number in `tests/test_all.py`, `docs/architecture.md` and `docs/product-vision.md` to the next fifty above what is there then, as `acceptance/test_011_02.py` wants it. That test allowed less than 1,850, and this plan changes it to 1,850 too.

## What a real model still has to show

The slice needs real Copilot sessions twice (criteria 8 and 10), on the owner's Copilot plan. Whoever builds it asks the owner first, with a number. A reasoned guess, not tried: 100 to 200 credits, which is $1 to $2.

## Not in it

- **`hosts` and `test_environment` with Copilot.** They are refused by name. ADR-0010 leaves them out at first.
- **A review by Copilot.** servo's review stays with Claude Code.
- **Both for one slice by plan,** such as Copilot for the first tries and Claude Code for the last. There is one `worker`, for `model` and for `escalate`. If the owner changes it on main, it counts from the next try on, as a changed `model` does.
- **The skill `setup`.** It doesn't offer Copilot, and `prove.py` tries a project's checks behind Claude Code's walls. The README says what differs behind Copilot's. That gets a slice if somebody misses it.
- **jig from Copilot's plugins.** hopper takes jig from Claude Code's plugins or from `$HOPPER_JIG`, as today. The same folder works in both.
- **Names of models that don't exist.** hopper has no list, as it would be out of date soon. How Copilot ends with such a name wasn't tried. If it is an error before any work, that is no try.
- **Linux.** The walls are `sandbox-exec`.

## Chosen without the owner

- A name of a model needs a digit, as today. So `auto` is refused: then nobody could say what built a slice.
- If nobody is logged in to Copilot, hopper stops, although `gh` is. Without a name of its own, Copilot took the login of `gh`, which was another account.
- Work that was finished just before the limit counts.
- A new version of Copilot is taken without a trial by hand, as with Claude Code. The trial before each try is what notices a wall that is gone.
- Claude Code has to be there only if it is the worker, or if `servo.json` asks for a review.
