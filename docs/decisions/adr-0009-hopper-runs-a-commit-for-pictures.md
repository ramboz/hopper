---
status: proposed
---

# ADR-0009: hopper runs a pushed commit for one thing, to take pictures of it

## Context

servo's reviewer reads and runs nothing. What is wrong on a screen can hardly be read in the code. A fresh reviewer who got only screenshots, in order and with the steps, found a message hidden on a phone that two sessions with a browser hadn't reported
([plan 003 in jig](https://github.com/ramboz/jig/blob/v3-lean/docs/specs/003-slices-that-help/spec.md)). So servo plans to take a folder of pictures ([its slice 059-04](https://github.com/ramboz/servo/blob/v1-lean/docs/specs/059-a-better-review/slice-04-pictures.md)).
Somebody has to take them from the commit that was pushed. The owner, 2026-12-30, asked whether hopper or the job on GitHub should: "hopper".

That can't be done without running what a worker wrote. [ADR-0004](adr-0004-hopper-runs-the-worker-behind-walls.md), point 5, forbids it: hopper runs nothing from the worker's clone, as it runs with the owner's login.

## Decision

1. **If main's `hopper.json` names a command for pictures, hopper runs the pushed commit once before each review,** with that command, and hands servo the pictures. Without it, all is as today.
2. **It runs behind the walls of [ADR-0008](adr-0008-the-project-starts-its-own-test-environment.md),** closed, without a login, and never in the worker's clone but in a new one that hopper makes. It is run only after servo's check has passed. hopper takes over nothing but pictures and the list of steps, and follows no link.
3. **The command is main's,** and so is what it installs. What the pull request changes in either counts only after the merge. The command, with all that it runs or loads, belongs in `owner_files`.
4. **hopper itself writes down which commit the pictures are of.** It doesn't look at them, and doesn't say whether anything is right.

## Options rejected

- **The worker takes them.** It is simplest, and needs no new walls. But then the one who is judged chooses what the reviewer sees.
- **The job on GitHub takes them.** It runs the pull request's code already, and would cover pull requests by hand too. It costs minutes and storage there.
- **servo takes them.** It would need walls and a browser of its own.

## Consequences

- Code of a worker runs a second time on this computer, with nobody watching. The walls of 0008 hold it, with the gaps named there. It can reach what listens on this computer.
- The app draws the pictures itself, so a pull request can draw a success that isn't one. servo's plan says that a picture never proves that something works.
- A pull request by hand has no pictures, unless its author gives servo a folder.

## Replaces

In 0004, point 5, "It runs nothing from it", for this one case. In 0008, points 1 and 3, that a command runs beside the worker, for one try and in a copy of main: for pictures, one also runs before a review, on the commit. All else in both stays.
