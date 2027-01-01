# hopper: guide for agents

Work happens on `main`. The branches `v0-lean` and `lean-pilot` are where this version was built, and nothing is added there. Keep `v0-lean`: jig's pages link to the trials in its `bench/`.

## What hopper does

It has approved slices built with nobody present. It picks a ready slice, claims it with a branch, runs a worker (`claude -p`) in a separate clone away from all
logins, takes its commits over, pushes them, opens a draft pull request, and asks servo for the review. It is one of four tools: jig guides,
servo judges pull requests, hopper runs workers, gauge reports.

## What hopper never does

- It never builds, judges, or changes a slice's status. It never accepts a plan or a decision.
- It never runs anything from a worker's clone, and never gives a worker a login.
- It never uses `bypassPermissions`, never forces a push, never pushes to the default branch, and never goes around a branch rule.
- It never merges, unless `hopper.json` on main says `"merge": "auto"` and both checks are green. Then it asks GitHub to.

## Read first

| File | For |
|---|---|
| [The plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md), in jig | What must stay in all four tools, and what may come next. If a page here says something else, the plan counts |
| [The status](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md), in jig | What is released, what was shown, and what is missing |
| [docs/architecture.md](docs/architecture.md) | The way of a slice, the walls, the folders |
| [ADR-0004](docs/decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) | Why it works this way |
| [docs/lean/decisions.md](docs/lean/decisions.md) | Which decisions hold |
| [Spec 004](docs/specs/004-unattended-run/spec.md) | The exact rules, slice by slice. Specs 005 to 008 add to them |

These, the [README](README.md) and the [vision](docs/product-vision.md) say what is true now. **Specs 001 to 003 and `CHANGELOG.md`
describe the first version.** Don't follow them, and don't correct them.

## How to work here

One slice is ready to build, [012-01](docs/specs/012-copilot-as-a-worker/slice-01-copilot-worker.md), by a session on a Mac and not by hopper. Those of specs 004 to 010 are done, and of [spec 011](docs/specs/011-the-projects-own-test-environment/spec.md) only slice 03 is open, a draft that waits for the owner. The next spec is 013. A small request is built directly. Large work, or what the owner wants planned, gets a plan first. Every change comes to `main` in a pull request, which servo judges by the rules on `main`.

1. Take a slice that is `ready`. Read it, its `spec.md` and the decisions it touches.
2. Write a failing test for each criterion, see it fail for the right reason, then write the least code that passes it.
3. Run the tests and ruff. A result that you haven't seen is not a pass, and what can't be determined is reported as unknown.
4. A fresh agent that hasn't seen your reasoning reviews the change against the slice, at most twice. That is `servo review`, after the push.
5. Set the slice to `done`. If the slice was wrong or silent somewhere, say what you chose under `## Notes`. Never weaken a criterion quietly.
6. Commit in small steps, in conventional form with a scope, such as `feat(claim): …`.

If the work goes against a decision that is kept, stop, and write the replacement you propose with `status: proposed`. Only the owner accepts it. New decisions
start at 0011; old files are not edited.

`.claude/settings.json` still turns on an older jig, the `jig-v3` plugin. Where its messages ask for trailers, `jig check` or `jig teeth`, this file counts. If a hook refuses something, don't work around it: tell the owner.

**Not allowed:** changing another branch, tagging, releasing, force-pushing, getting past a failed check or a branch rule, and putting a real secret or a path
from your computer in a file. Tests that need something like a token put it together when they run.

## Tests

```bash
python3 -I -m venv .venv && .venv/bin/python -I -m pip install -q pytest==8.4.2 pytest-xdist==3.8.0 ruff==0.15.17    # once; a worker of hopper has it
.venv/bin/pytest -q -n 3 tests/test_choose.py            # one file: what you need while you build
.venv/bin/pytest -q -n 3 tests --ignore=tests/test_all.py --ignore=tests/test_finish.py --ignore=tests/test_behind.py --ignore=tests/test_try.py    # all of them, in three parts
.venv/bin/pytest -q -n 3 tests/test_all.py tests/test_finish.py
.venv/bin/pytest -q -n 3 tests/test_behind.py tests/test_try.py
.venv/bin/pytest -q -n 3 acceptance/test_007_01.py        # the acceptance tests of one slice, in a call of their own
.venv/bin/ruff check --no-respect-gitignore . --extend-exclude acceptance    # style. It names files that git ignores too
python3 scripts/validate_manifests.py
python3 scripts/build_host_packages.py --check          # after a change in hopper/ or skills/, run it without --check first
```

While you build, run single files. Run the three parts and the rest once, at the end. A part takes several minutes, so give every command of pytest a timeout of 10 minutes: the usual 2 stop it halfway,
and a run that was stopped is not a pass.

`acceptance/` has the tests of the slices in spec 005 and later. Behind the walls around a worker, tests that need a port, `ps` or `/tmp` are skipped:
servo runs them on GitHub.

Python 3.9 has to work, with only the standard library. Tests use a stand-in for `claude`: a real one costs money and needs a cap that the plan allows. Pushing
a branch runs nothing on GitHub, only a pull request does, so run the tests yourself.
