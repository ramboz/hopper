# hopper

> *hopper (noun): the funnel on a machine that feeds stock in at a steady rate.*

hopper has the work you approved built while you are away. It takes one planned slice after the other, has Claude Code build it in a closed-off copy
of your project, and leaves you a pull request that has been checked and reviewed. It is a draft until both have passed.

**This is the `v0-lean` branch. It is not released and still being built: you can't use it on a project yet.**
[status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md) says what works today. The released version is on
[`main`](https://github.com/ramboz/hopper/tree/main), and it works differently.

## What you will get

1. You merge a plan: small slices with criteria and tests, written with [jig](https://github.com/ramboz/jig/tree/v3-lean).
2. You run `hopper run --all`, or let a scheduler run it, and leave.
3. For each slice, a worker builds it in its own clone, without your logins and within a cost cap.
4. [servo](https://github.com/ramboz/servo/tree/v1-lean) checks the pull request by the rules on your main branch, and a fresh agent reviews it. If one of them
   fails, a second worker gets the reasons.
5. You come back to pull requests that are ready to merge, labelled `stuck` with the reasons, or stopped with a proposed decision, because the
   slice went against an earlier one.

You merge. hopper does so only if you say so in `hopper.json`.

## Who it is for

For developers with a project on GitHub that has tests, who plan in small slices. Without tests that say what is right, there is nothing to hold a worker to.

## Setting up a project

None of this works yet. It is what [spec 004](docs/specs/004-unattended-run/spec.md) asks for.

You need a Mac, git, Python 3.9 or later, Claude Code and `gh`, both logged in, the `servo` command, the plugin `jig-lean`, and a project on GitHub that is set up for servo.

Then merge a `hopper.json` into your main branch:

```json
{
  "model": "<full model name>",
  "max_usd": 2.0,
  "max_usd_per_day": 10.0,
  "minutes": 30,
  "hosts": [],
  "setup": "python3 -m venv .venv && .venv/bin/pip install -q pytest",
  "merge": "owner"
}
```

| Key | Meaning |
|---|---|
| `model` | the worker's model, by its full name |
| `max_usd`, `minutes` | the cap for one try. A slice gets at most two |
| `max_usd_per_day` | the limit for all that hopper starts for this project on this computer in a day, reviews included |
| `hosts` | the hosts that the worker may reach. Best left empty |
| `setup` | installs what the tests need, before the worker starts, as the worker has no network |
| `merge` | `owner`: you merge. `auto`: hopper asks GitHub to merge once both checks are green |

## Commands

| Command | What it does | State |
|---|---|---|
| `hopper run` | builds the next slice | planned |
| `hopper run --all` | builds one after the other until nothing can be started | planned |
| `hopper status` | shows what is claimed, stopped or stuck and why, what is next, and what was spent today | planned |

`hopper next`, `claim`, `claims`, `release` and `run --once` are in the code today. They are the released version's, need jig v3 and servo v1, and will be
removed.

## Honest limits

- **It isn't finished.** The walls around the worker are being tested first, and the rest is built on them.
- **The walls are Claude Code's sandbox**, tried on macOS. They are not a separate machine.
- **Good tests are up to you.** What neither your tests nor the review notices gets through.
- **The costs are those that Claude Code reports.** With a Claude plan that is an estimate, not a bill.
- **The limit per day counts one computer.** Two computers have a limit each.
- **The work reaches GitHub before a person has seen it**, as a draft. In a public repo everyone can see it.
- **Only GitHub, only Claude Code as the worker, and only one repo at a time.**
- **It doesn't wake up by itself.** A scheduler has to start it.

## Read more

| Page | What it answers |
|---|---|
| [Vision](docs/product-vision.md) | Why hopper exists, and what it won't become |
| [Architecture](docs/architecture.md) | The way of a slice, the walls, the files |
| [ADR-0004](docs/decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) | Why hopper starts the worker itself |
| [AGENTS.md](AGENTS.md) | How to work on hopper |

Other pages in `docs/` describe v0. License: [MIT](LICENSE).
