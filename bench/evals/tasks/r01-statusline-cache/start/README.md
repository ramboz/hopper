# gauge

gauge is the pegboard's read-only lens on AI spend and releases. For each project it
answers two questions:

- **Where did the spend go?** By project, activity, release (shaper), spec and slice (jig),
  in each host's own unit: Claude Code in USD, Copilot CLI in credits, Codex in tokens.
- **Will each release hold?** Release progress, forecast, RAG health, and which project
  needs a hand next.

It is a command-line tool. `gauge spend` and `gauge status` print JSON or markdown, and
a `gauge` skill on each host (Claude Code, Codex, GitHub Copilot CLI) shows the tables in
the chat. gauge never writes to the projects it reads, and it never turns an unknown
value into zero.

> Status: v1. The first release is `v1.0.0-beta.1`, a GitHub pre-release made by
> release-please.

```sh
python3 -m gauge --help        # or bin/gauge --help
```

Python 3.9 or later, standard library only.

## `gauge spend`

```sh
gauge spend [--by DIMS] [--since YYYY-MM-DD] [--host claude|copilot|codex]
            [--project OWNER/NAME] [--json | --md]
```

`DIMS` is a comma list of `project`, `activity`, `release`, `spec`, `slice`, `host`,
`model`, `agent`, `skill`, `session`, `month`. The default is `project,activity`.
Markdown (`--md`) is the default output: one table per host, plus the evidence shares.

Each host is reported in its own unit: Claude Code in USD, Copilot CLI in credits,
Codex in tokens. Units are never added together.

- A dimension with no value shows as `unattributed`.
- A session the host hasn't priced yet is counted in `not_yet_priced`, never as zero.
- `agent` reads `main` for the main agent. Spend the host never itemised reads
  `unattributed`.
- A host with no spend has `total: null` and the text "no spend found".

`--json` prints one object, the contract for other tools:

```json
{"v": 1, "by": ["release", "slice"],
 "hosts": {
  "claude": {"unit": "usd", "total": 1.5, "sessions": 2,
             "groups": [{"key": {"release": "checkout-v2", "slice": "007-02"},
                         "amount": 1.2, "share": 0.8, "calls": 3, "sessions": 1}],
             "item_sources": {"tag": 0.8, "request": 0.2},
             "activity_sources": {"tag": 0.8, "subagent": 0.15, "guess": 0.05},
             "not_yet_priced": 1},
  "copilot": {"unit": "credits", "...": "..."},
  "codex": {"unit": null, "total": null, "sessions": 0, "groups": [],
            "item_sources": {}, "activity_sources": {}, "not_yet_priced": 0}},
 "warnings": []}
```

- `item_sources` gives the share of the amount resting on each kind of spec and slice
  evidence: `tag`, `run`, `branch`, `trailer`, `file`, `request` or `none`.
- `activity_sources` does the same for activity.

Spend comes from jig's `cost.py` at a pinned commit (set `GAUGE_COST_PY` to use a jig
checkout instead). Projects come from the registry, read from `$GAUGE_CONFIG`, else
`~/.config/gauge/config.json`:

```json
{"version": 1, "projects": [{"id": "owner/name", "path": "~/code/name"}]}
```

Exit code 2 means gauge can't report: no registry, or `cost.py` missing or failing.

## `gauge status`

```sh
gauge status [--project OWNER/NAME] [--history-days N] [--json | --md]
```

For each registered project, `gauge status` lists its shaper releases, plus any release
its specs link to that has no plan file. Each release shows:

- progress: done of total slices, from the specs whose `release:` names it;
- a forecast and its RAG colour (ADR-0012, ADR-0013, ADR-0018);
- its spend per host.

The forecast is computed from the release's progress history in git (`--history-days`,
default 120) and the targets in the registry: `deadline` and `appetiteWindow`, each a
date or `unknown`. It is one of:

- `on_track` or `at_risk` against a deadline;
- `within-appetite` or `over-appetite` against an appetite window;
- `advancing` or `stalled` with no target;
- `closed` once shipped or dropped;
- `unknown`, with a reason.

A project with no plans reads `unknown (no-release-plan)`. The attention queue then
orders every open release, across projects, by tier, with the reasons that put it
there. If spend can't be read, `status` still reports, with spend `unknown` and a
warning.

```json
{"v": 1,
 "projects": [{"id": "acme/shop", "specs": 2, "slices": 2,
               "spend": {"claude": {"unit": "usd", "amount": 1.5}},
               "not_yet_priced": {"claude": 1},
               "releases": [{"slug": "checkout-v2", "title": "Checkout v2",
                             "status": "committed", "plan": true,
                             "progress": {"done": 1, "total": 2, "pct": 50,
                                          "scope_change": 0},
                             "forecast": "unknown", "reason": "insufficient-history",
                             "rag": "gray",
                             "spend": {"claude": {"unit": "usd", "amount": 1.5}}}]}],
 "attention": [{"project": "acme/shop", "release": "checkout-v2", "tier": 4,
                "reasons": [{"source": null, "reason": "no signal"}]}],
 "warnings": []}
```

`progress.scope_change` is the change in the release's slice count over the last 14
days (`null` with no history). Markdown shows it next to progress when it isn't zero, as
`, scope +9`. A project without plans also carries `"forecast": {"forecast": "unknown", "reason":
"no-release-plan", "rag": "gray"}`. Spend and `not_yet_priced` are `null` when spend
can't be read.

## Install on a host

gauge ships as a plugin for Claude Code, Codex and GitHub Copilot CLI. Each plugin holds
the `gauge` CLI and a `gauge` skill, which runs the CLI and shows its tables in the chat.

- Claude Code: `claude plugin marketplace add ramboz/gauge`, then
  `claude plugin install gauge@gauge`.
- Copilot CLI: `copilot plugin marketplace add ramboz/gauge`, then
  `copilot plugin install gauge@gauge`.
- Codex: `codex plugin marketplace add ramboz/gauge`, then `codex plugin add gauge@gauge`.

## Claude Code statusline

`gauge statusline` prints one line for Claude Code's statusline: the release you're
working on, its progress, its forecast and RAG, and its spend so far. For example:

```text
gauge · checkout-v2 1/2 · 🟢 on_track · claude $1.50
```

The release is the one named by a `hopper/NNN-MM` branch's slice, otherwise the
project's only open release. Otherwise the line shows the project's spend. Outside a
registered project it prints nothing.

A plugin cannot set a statusline, so add it yourself to `~/.claude/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 /path/to/gauge/bin/gauge statusline"
  }
}
```

Point `command` at your gauge: a clone's `bin/gauge`, or the installed plugin's. Ask the
`gauge` skill for the snippet and it fills in the installed path. That path includes the
plugin version, so update it after an upgrade.

The line is computed live each time Claude Code refreshes it, so on a slow machine it
may show late. It reads only the last 90 days of history and spend, from the release's
start when that is more recent. It ends with `· 90d` when older history was left out.

## Read more

- Release plan: [docs/releases/gauge-v1.md](docs/releases/gauge-v1.md)
- Why it looks like this: [docs/research/gauge-modernization.md](docs/research/gauge-modernization.md)
- Decisions:
  - [ADR-0019: spend and release lens](docs/decisions/adr-0019-pegboard-spend-and-release-lens.md)
  - [ADR-0020: Python standard library](docs/decisions/adr-0020-python-stdlib-runtime.md)
  - [ADR-0021: the host is the UI](docs/decisions/adr-0021-host-is-the-ui.md)
  - [ADR-0022: spend from jig's cost.py](docs/decisions/adr-0022-spend-record-and-attribution.md)
  - [ADR-0023: jig v3 plugin and sibling tooling](docs/decisions/adr-0023-jig-v3-plugin-and-sibling-tooling.md)

## Provenance and license

License: [MIT](LICENSE).
