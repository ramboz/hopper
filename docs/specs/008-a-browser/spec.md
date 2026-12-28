---
status: ready
---

# Spec 008: tests that need a browser

## Why

Many web projects test in a real browser. On macOS, no browser starts behind the walls. So a worker can't run those tests, and only GitHub sees its work in a browser. The first larger project that hopper is to be tried on is
one of them.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [Tests that need a browser](slice-01-browser.md) | 007-03, 007-04 |

One slice, as none of its parts is of use alone: without the walls it isn't safe, and without `prove.py` a project can't be set up with it. It comes after spec 007 because it says what is missing in the way of 007-01, and changes the
same files.

## Who builds it

**Not a worker of hopper.** macOS doesn't let one sandbox start inside another. So a worker could neither start the browser's walls nor run `bench/walls`. A session on a Mac builds it, when the owner says so.

At first the slice named no `tests:`, so that hopper would leave it alone. But servo lets a slice become `done` only with acceptance tests that are on main already. So the owner's tests came in with a pull request of their own, after the
slice was built and before it was merged. **Between those two merges, nobody should start `hopper run` here:** it would take the slice for one that is ready, and pay for a worker that can't build it.

## Size

When this was planned, spec 007 was to need about 1250 lines of Python in `hopper/`, and this slice needs about 130. So the limit rose to 1400. Since then spec 007 got three more slices, and ends with 1385. With this slice that
makes about 1515, so the owner raised the limit to 1550.
The slice then took about 215 lines and not 130, which makes about 1600. The trial that the first number came from had left out the checks of the settings, the cleaning up after each kind of end, and what keeps a worker from
blocking the helper. So the owner raised the limit to 1650. The two tests in `acceptance/` that belong to the owner hold 1650 already.
This slice changes the number in `tests/test_all.py` (`test_the_size`), as a plan may not touch `tests/`.

## What the owner decided on 2026-12-27

- **[ADR-0007](../../decisions/adr-0007-a-test-environment-beside-the-worker.md):** there may be a test environment beside the worker, by the rules for each kind. This spec builds the first kind, a browser.
- **The limit of 1650 lines.** It was 1400 at first, and then 1550.

## Not in scope

- Other kinds, such as an Android emulator. ADR-0007 says what each needs first.
- SDKs in `~/Library`, which `tools` refuses. A project that needs one gets a slice for it.
- Linux, the full Chrome, Firefox and WebKit.
- Installing the browser. The owner does that once.
- Pages on the internet. The browser reaches this computer only, also if `hosts` names some.
- Tests that talk to the browser over a pipe and not over a port, as with `pipe: true` in Puppeteer. They fail, and the script says why.
