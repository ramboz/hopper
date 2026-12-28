---
status: ready
---

# Spec 004: from a merged plan to reviewed drafts, with nobody present

## Why

Today's `hopper run --once` starts what servo v1 prints and trusts what servo v1 recorded. Both go
([ADR-0004](../../decisions/)). hopper now starts the worker itself, behind walls, and hands its work to the check and the review on
GitHub. The way of a slice and the safety rules are in
[the plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md); this spec makes them testable.

## What a project has

`servo.json` and its workflow (servo spec 055), and `hopper.json` at the root. hopper reads both from the remote's default branch, never
from the working copy:

```json
{
  "model": "<full model name>",
  "max_usd": 2.0,
  "max_usd_per_day": 10.0,
  "minutes": 30,
  "hosts": [],
  "setup": "python3 -I -m venv .venv && .venv/bin/python -I -m pip install -q pytest",
  "merge": "owner"
}
```

- `max_usd` caps one try of a worker. `max_usd_per_day` caps everything that hopper starts on this computer for this project in one day,
  the reviews included.
- `hosts` are those the worker may reach. `tools` is optional: folders in the owner's home with programs that the project's tests need, such as
  `["~/.pyenv"]`. The worker may read them, never write. `setup` is optional: hopper runs it on the default branch's code before the worker starts, as
  the worker has no network to install anything.
- `merge` is `owner` (the default) or `auto`.

A slice may say `needs: 001-01`, or `needs: [001-01, 001-02]`: it waits until those are `done` on the default branch.

## Notes

- The skill `setup` writes pytest as the program `.venv/bin/pytest`, never `python -m pytest`, which loads a file of the project folder, such as
  `pluggy.py`, in place of a part of pytest. It prefers an installed project to `pythonpath = ["."]`: with that, a file such as `readline.py` in the
  folder still gets through. In an installed one, `src/sitecustomize.py` or the `entry_points.txt` of a made-up `*.dist-info` did, so these are in `owner_files`.
  That doesn't stop all code that is written to deceive the check: the review and the owner are there for that.
- prove.py plans a second slice whose test is no code at all. A check that looks into `acceptance/` fails on it, as it would on the first of two real slices, where both tries
  would be paid for nothing. It also refuses the limits and owners that `hopper run` would refuse.
- For setuptools, the skill names packages with `packages.find`, as `packages = ["app"]` leaves subpackages out of the wheel, which an editable install hides.
- The skill `setup` named `claude-opus-5-6` as the worker's model, with `max_usd` 3. In the demo, `claude-sonnet-5-6` left two of six slices stuck, and Opus got both merged. Since
  006-01 it names Sonnet with 1.5 and Opus in `escalate`.

## Words used here

- **main:** the default branch of the remote, whatever its name.
- **Try:** one worker on one slice. A slice gets two, or four with `escalate` in `hopper.json` ([006-01](../006-fewer-stops/slice-01-escalate.md)).
- **Take over:** fetch the worker's commits out of its clone.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [The next slice, and what it may cost](slice-01-choose.md) | — |
| 02 | [One try, from the claim to the draft](slice-02-one-try.md) | 01, servo 055-03 |
| 03 | [The check, the review and the second try](slice-03-checked.md) | 02, servo 055-04 |
| 04 | [All of them, and what is going on](slice-04-all-and-status.md) | 03 |

## Size

At most 1050 lines of Python in `hopper/`, without empty lines, held by a test. The plan said 700. Slices 01 and 02 need 717 with the walls (188), which
were not foreseen at that size, and nothing in them is unasked for. The coordinator raised it to 900 on 2026-12-25, and to 950 after the
last review: asking for the check again before the merge, naming what a run kept back, and pull requests that were closed or get no job. It reports both. 1050 is
from the same day: with 950 and no line to spare, a worker joined unrelated lines to make room for its change.
Spec 006 raised it to 1200, spec 007 to 1300, and spec 008 to 1650. The modules that served
servo v1 (`run`, `publish`, `versions`, `claims`, `release`, `next`, `claim`) are gone, with their tests and commands.

## Not in scope

- Codex and Copilot as workers, GitHub Actions as the place to run, a GitHub account for the worker, merging by risk: later.
- Several workers at the same time in one hopper. Two hoppers on one project are safe, and that is all.
- Waking up by itself: the host's scheduler starts `hopper run --all`.

## Risks

- **The day's limit is per computer.** The log is local, so two computers have a limit each.
- **The cost is what Claude Code reports.** A run that reports none counts as its whole cap.
- **The reasons that a second worker gets come from a job that ran the first worker's code.** They are text for a worker behind the same
  walls, and nothing else reads them.

## What the owner decided

2026-12-25: the plan is approved, and the coordinator marks specs `ready` within it ("I don't want to have to approve every step until we
have a usable e2e demo working that I can test on my projects."). This spec was marked `ready` under that line.
