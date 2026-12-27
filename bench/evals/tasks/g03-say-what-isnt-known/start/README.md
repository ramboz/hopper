# gauge

> *gauge (noun): an instrument that shows a measure and changes nothing.*

gauge tells you what your AI agents built, what it cost, and what is stuck. It is a command-line tool that only reads.

| Command | Answers | State |
|---|---|---|
| `gauge report` | what did [hopper](https://github.com/ramboz/hopper) build, what waits for me, what is stuck, and what did it cost? | works |
| `gauge spend` | where did the spending of my own sessions go? | works |
| `gauge status` | will each release hold? | works |
| `gauge statusline` | the same in one line, for Claude Code | works |

## Who it is for

For one person who has agents build things in one or more projects. If you only want to know what one session cost, your agent can tell you that itself.

## Set-up

You need git and Python 3.9 or later, and for `gauge report` also [`gh`](https://cli.github.com) with a login. There is no release of this branch, so you run it from a clone:

```sh
git clone --branch v1-lean https://github.com/ramboz/gauge.git ~/gauge-lean
```

Now `gauge report` works, in the folder of a project that hopper builds:

```sh
python3 ~/gauge-lean/bin/gauge report
```

The other commands need a list of your projects, in `~/.config/gauge/config.json`, or in the file that `$GAUGE_CONFIG` names:

```json
{"version": 1, "projects": [{"id": "owner/name", "path": "~/code/name"}]}
```

Then:

```sh
python3 ~/gauge-lean/bin/gauge spend
```

The first run fetches one file from jig, `cost.py` at a fixed commit, and reads all your session logs, which can take minutes. Later runs read only what is new. If
gauge can't report, for instance as there is no list of projects, it says why and exits with 2.

To remove gauge, delete the clone, the list and the folder `gauge` in your user cache.

## `gauge report`

```sh
gauge report [--since WHEN] [--json]
```

Run it in the project's folder after hopper has worked. `WHEN` is a day or a minute in your time, such as `2026-03-01` or `2026-03-01T18:30`.

```text
hopper in acme/shop, 2026-03-02 07:15

Merged: 1
  001-01  feat: Show the price with tax
      by hopper, 2026-03-01 22:41
      tries: 1, $0.62; reviews: 1, $0.11
      https://github.com/acme/shop/pull/7

Waiting for you: 1
  001-02  feat: Round to five cents
      ready for review
      servo passed, servo-review passed
      next: merge it or close it
      tries: 2, at least $1.20 (1 without a known cost, for which hopper counts the cap of $1.50); reviews: 1, $0.09
      https://github.com/acme/shop/pull/8

Cost: at least $2.02 (1 without a known cost, for which hopper counts the cap of $1.50)
      tries: 3, at least $1.82 (1 without a known cost, for which hopper counts the cap of $1.50); reviews: 2, $0.20
```

- Tries, costs and reasons come from hopper's log on this computer, the state of a pull request from GitHub. Without `gh` or a network you get what the log says, marked so.
- If hopper's last run ended early, the report says so at the top: `hopper stopped early at 2026-03-01 23:41: the day's limit: …`.
- What isn't known stands at the end: lines of the log that can't be read, slices that another computer built, no answer from GitHub.
- With `--since`, tries and costs are those that started since then. What isn't merged or closed is shown however old it is, and the report says how many
  earlier runs it leaves out.
- Which slice comes next, and why one wasn't started, is a question for `hopper status`.

`--json` prints the same as data. An amount has `usd`, which is `null` if nothing of it is known, and `complete`, which is `false` if a part of it isn't:

```json
{"v": 1, "project": "acme/shop", "log": true, "github": true,
 "slices": [{"slice": "001-02", "state": "waiting", "state_from": "github", "decision": false,
             "next": "merge it or close it", "reason": null, "pr": "https://github.com/acme/shop/pull/8",
             "checks": {"servo": "passed", "servo-review": "passed"}, "tries": 2,
             "cost": {"builder": {"usd": 1.2, "complete": false, "runs": 2, "unknown_runs": 1,
                                  "running": 0, "cap_usd": 1.5}}}],
 "unreadable_lines": 0, "unknown_kinds": {}, "not_known": []}
```

This example is shortened: there are a few more keys. `state` is `merged`, `waiting`, `stuck`, `held_up`, `open` or `closed`.

## `gauge spend`

```sh
gauge spend [--by DIMS] [--since YYYY-MM-DD] [--host claude|copilot|codex]
            [--project OWNER/NAME] [--json | --md]
```

`DIMS` is a comma list of `project`, `activity`, `release`, `spec`, `slice`, `host`, `model`, `agent`, `skill`, `session` and `month`. Without it you get
`project,activity`.

- Each host has its own table and unit: Claude Code in USD, Copilot CLI in credits, Codex in tokens. They are never added together.
- What can't be tied to anything is `unattributed`.
- A session that the host hasn't priced yet is counted in `not_yet_priced`, never as zero.

`--json` prints one object:

```json
{"v": 1, "by": ["spec", "slice"],
 "hosts": {
  "claude": {"unit": "usd", "total": 1.5, "sessions": 2,
             "groups": [{"key": {"spec": "007", "slice": "007-02"},
                         "amount": 1.2, "share": 0.8, "calls": 3, "sessions": 1}],
             "item_sources": {"tag": 0.8, "request": 0.2},
             "activity_sources": {"tag": 0.8, "subagent": 0.15, "guess": 0.05},
             "not_yet_priced": 1}},
 "warnings": []}
```

`item_sources` says how much of the amount rests on which evidence for its spec and slice: `tag`, `run`, `branch`, `trailer`, `file`, `request` or `none`.
`activity_sources` does the same for the activity.

## `gauge status`

```sh
gauge status [--project OWNER/NAME] [--history-days N] [--json | --md]
```

For projects with release plans in `docs/releases/`, written with shaper: how many slices of each release are done, whether it will make its date, a colour, what it cost, and
a list of what needs attention first. Dates come from the list of projects (`deadline`, `appetiteWindow`). Without enough history the forecast is `unknown`, with
the reason.

```json
{"v": 1,
 "projects": [{"id": "acme/shop", "specs": 2, "slices": 2,
               "releases": [{"slug": "checkout-v2", "status": "committed",
                             "progress": {"done": 1, "total": 2, "pct": 50, "scope_change": 0},
                             "forecast": "unknown", "reason": "insufficient-history", "rag": "gray",
                             "spend": {"claude": {"unit": "usd", "amount": 1.5}}}]}],
 "attention": [{"project": "acme/shop", "release": "checkout-v2", "tier": 4,
                "reasons": [{"source": null, "reason": "no signal"}]}],
 "warnings": []}
```

This example is shortened: there are a few more keys.

## Claude Code statusline

`gauge statusline` prints one line on the release you are working on, or on the project's spending if there is none:

```text
gauge · checkout-v2 1/2 · 🟢 on_track · claude $1.50
```

A plugin cannot set a statusline, so add it yourself to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 /path/to/gauge/bin/gauge statusline"
  }
}
```

The line comes from a cache in `<user cache>/gauge/statusline/`. Once it is 15 minutes old, it shows its age, such as `· 20m`, and is refreshed in the background. Until
the first one is ready you see `gauge · owner/name · …`. `--live` works it out now. It reads the last 90 days, and ends with `· 90d` if there is more.

## Honest limits

- **The amounts of `gauge spend` and `gauge status` don't include what the lean hopper's workers and reviews cost.** Those leave no session log. Their cost is
  in hopper's log, and `gauge report` adds it up. A `servo review` that you start by hand is in neither.
- **hopper's log is on the computer it ran on.** `gauge report` shows the pull requests of another computer, but not their tries and costs.
- **The log can't tell a running hopper from one that was killed** during a try or a review. The report says until when the run may last.
- **Amounts are what the host reported.** With a subscription that is an estimate, not a bill.
- **Tying a session to a slice is a best guess** when only the text of the request points to it. The report says how much rests on that.
- **It needs the session logs.** What the host has deleted is not counted.

## Read more

| Page | What it answers |
|---|---|
| [Vision](docs/product-vision.md) | Why gauge exists, and what it won't become |
| [Architecture](docs/architecture.md) | Where the numbers come from, and what isn't seen |
| Earlier decisions | What still holds, among them [0019](docs/decisions/adr-0019-pegboard-spend-and-release-lens.md) (what gauge reports), [0025](docs/decisions/adr-0025-report-from-hoppers-log-and-github.md) (`gauge report`), [0020](docs/decisions/adr-0020-python-stdlib-runtime.md) (Python), [0021](docs/decisions/adr-0021-host-is-the-ui.md) (no screen of its own), [0022](docs/decisions/adr-0022-spend-record-and-attribution.md) (costs) and [0023](docs/decisions/adr-0023-jig-v3-plugin-and-sibling-tooling.md) (packages) |

Other pages in `docs/` describe earlier versions, such as [the plan of version 1](docs/releases/gauge-v1.md).

License: [MIT](LICENSE).
