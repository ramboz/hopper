---
status: draft
---

# Spec 011: the project's own test environment

## Why

A builder has to see what it built. For a project with a screen that means a browser, and later maybe an emulator. hopper can start one kind of browser, for Puppeteer. The second project with a screen uses Playwright, so a worker there
can't run its browser tests at all. [ADR-0008](../../decisions/adr-0008-the-project-starts-its-own-test-environment.md) says how this is solved for every tool at once: the project names a command, and hopper shuts it in.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [A command of the project](slice-01-command.md) | ADR-0008 |
| 02 | [The browser goes out of hopper](slice-02-browser-goes.md) | 011-01, and a trial in the project that uses it |
| 03 | [Pictures for the review](slice-03-pictures.md) | 011-01, 011-02, ADR-0009, and slice 059-04 in servo |

They are cut because the second takes something away that a project uses today. It comes only when 01 has shown that it can carry that project.
The third runs what a worker wrote, which is hard to take back once projects count on it, and waits for servo. It comes after 02, so that the limit of lines doesn't have to rise further than for 01.

## Who builds it

A session on a Mac, not a worker of hopper: macOS doesn't start one sandbox inside another, so a worker can't try the walls. It was the same with [spec 008](../008-a-browser/spec.md). servo lets a slice become `done` only with acceptance tests that are
on main. Those of slices 01 and 02 are in `acceptance/`. **From the moment one of them is `ready` until it is merged, nobody should start `hopper run` here:** it would take the slice, and pay for a worker that can't build it.

## Size

`hopper/` has 1,648 lines, and the limit is 1,650. A version of slice 01 that was made only to try its tests, and isn't kept, took 146 and ended at 1,794. Slice 02 takes about 200 out, which is reasoned and not tried. So the limit is 1,800 for slice 01, which is tight, and goes down again with slice 02, to what is there then. Slice 03 may need about 100 more, which is a guess. The owner's two
tests with that number held 1,800. Once slice 01 was built and reviewed twice, it took 199 and ended at 1,847, so the owner raised the limit to 1,850 the same day, until slice 02. A version of slice 02 that was made only to try its tests, and isn't kept, ended at 1,642. That makes the limit 1,650, so slice 03 needs a higher one again. The slice changes it in `tests/test_all.py`, `docs/architecture.md` and `docs/product-vision.md`.

## Questions for the owner

1. **Does a project wait for real websites or an emulator?** If so, `"walls": false` gets a slice, after a trial in that project. Until then, those tests run on GitHub only.

**Settled on 2026-12-30:** the owner accepted ADR-0008. It gives up the list of options that a worker may use, for walls that hold for every tool. They also accepted [ADR-0009](../../decisions/adr-0009-hopper-runs-a-commit-for-pictures.md), which lets hopper run a pushed commit, behind those walls and for pictures only. And the limit may rise to 1,800 lines until slice 02.

## Not in it

- `"walls": false`, Android and Apple's simulator. ADR-0008 says what each needs first.
- **A proxy that lets a browser reach the websites on a list.** ADR-0008 rejects it as too much for a need that nobody has. On 2026-12-30 the owner called it a good way that waits until a real need shows. That is a project that has to test against a real website, such as its own test site. Fonts are no such need: a project can keep
  them in its own files. The proxy then gets a decision of its own, which also says what a worker could send to a site on the list.
- Linux: the walls are `sandbox-exec`, as for the browser.
- Installing browsers or databases. The owner does that once.
- More than one command for the same purpose. A script can start several things.
