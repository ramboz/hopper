# hopper

> *hopper (noun): the funnel on a machine that feeds stock in at a steady rate.*

hopper has the work you approved built while you are away. It takes one planned slice after the other, has Claude Code or GitHub Copilot CLI build it in a closed-off copy
of your project, and leaves you a pull request that has been checked and reviewed. It is a draft until both have passed.

**This is a beta.** The [releases](https://github.com/ramboz/hopper/releases) have the versions to install, and `main` may be ahead of them. [status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md) says what has been tried for real.
[0.1.2](https://github.com/ramboz/hopper/tree/v0.1.2) and earlier work differently.

## What you get

1. You merge a plan: small slices with criteria and tests, written with [jig](https://github.com/ramboz/jig/tree/v3-lean).
2. You run `hopper run --all`, or let a scheduler run it, and leave.
3. For each slice, a worker builds it in its own clone, without your logins and within a cost cap.
4. [servo](https://github.com/ramboz/servo/tree/v1-lean) checks the pull request by the rules on your main branch, and a fresh agent reviews it. If one of them
   fails, a second worker gets the reasons. If that fails too, a stronger model gets two tries, if you name one.
5. You come back to pull requests that are ready to merge, labelled `stuck` with the reasons, or stopped with a proposed decision, because the
   slice went against an earlier one.

Each pull request tells you the slice, the try, the model and the cost, and then, in the worker's own words, what changes, how it was done, what to look at
and how it was tested. hopper hasn't checked those words, and says so. It adds a space where GitHub would take them for more than text, as in `fixes # 12`,
so nothing in them is hidden or closes an issue. If the worker left no description, you see how the slice or the proposed decision begins.

You merge. hopper does so only if you say so in `hopper.json`.

## Who it is for

For developers with a project on GitHub that has tests, who plan in small slices. Without tests that say what is right, there is nothing to hold a worker to.

## Setting up a project

**[Try it on your own project](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/try-it.md)** goes through all of it in ten steps, for the released versions, also how to remove it again. In short: install
the plugins `jig`, version 3 or later, `servo`, version 1 or later, and `hopper` for the project. `jig-lean` is the older name of `jig`, and works too. You need no clone of them. The [pegboard for the betas](https://github.com/ramboz/ai-pegboard/tree/beta) has the newest beta of each:

```sh
claude plugin marketplace add ramboz/ai-pegboard#beta
claude plugin install jig@ai-pegboard-beta --scope local
claude plugin install servo@ai-pegboard-beta --scope local
claude plugin install hopper@ai-pegboard-beta --scope local
```

Then type `/hopper:setup` in Claude Code. The skill writes `servo.json`, `hopper.json` and the workflow, tries them for free, and asks before it changes anything that exists.
The rest of this section is for doing it by hand.

You need a Mac, git, Python 3.9 or later, Claude Code (2.1.326 or later) and `gh`, both logged in, the plugin `jig`, version 3 or later (or `jig-lean`, its older name), and a clone of a project on GitHub that is set up for
[servo](https://github.com/ramboz/servo/blob/v1-lean/check/README.md). Its `servo.json` has to name `hopper/**` in `workers`, and for the review your GitHub login in `owners`.

servo comes as the plugin `servo`, version 1 or later, installed in Claude Code, or as a command `servo` in your `PATH`. hopper takes the command in the `PATH` first, and else the plugin's `bin/servo`.
To use another one, or if jig's plugin isn't installed in Claude Code, name them in the environment:

```sh
export HOPPER_SERVO="/path/to/servo/check/servo"
export HOPPER_JIG="/path/to/jig/v3/lean"
```

It looks for the plugin in `~/.claude`, or where `CLAUDE_CONFIG_DIR` points if that is set.

hopper works for the default branch of your project. `export HOPPER_BRANCH="next"` names another: hopper reads the settings and slices there, opens the pull requests
against it, and never pushes to it.

Then merge a `hopper.json` into your main branch:

```json
{
  "model": "<full model name>",
  "max_usd": 1.5,
  "escalate": {"model": "<full name of a stronger model>", "max_usd": 3.0},
  "max_usd_per_day": 10.0,
  "minutes": 30,
  "hosts": [],
  "local_servers": false,
  "setup": "python3 -I -m venv .venv && .venv/bin/python -I -m pip install -q pytest",
  "merge": "owner"
}
```

| Key | Meaning |
|---|---|
| `worker` | who builds: `claude` or `copilot`. Optional, `claude` without it. [What differs with Copilot](#copilot-as-the-worker) |
| `model` | the worker's model, by its full name |
| `max_usd`, `minutes` | the cap for one try. A slice gets two |
| `escalate` | a stronger `model` with a `max_usd` of its own, for two more tries if both have failed. Optional. It needs `"rounds": 4` in `review` of `servo.json`, a review for each try |
| `max_usd_per_day` | the limit for all that hopper starts for this project on this computer in a day, reviews included |
| `hosts` | the hosts that the worker may reach. Best left empty |
| `local_servers` | `true` if the tests start a server on this computer. Read [what it opens](#tests-that-start-a-server) first. Optional, `false` without it |
| `test_environment` | what runs beside the worker for its tests: [a command of the project](#a-command-of-your-own-beside-the-worker), such as for the browsers of Playwright or Puppeteer. Optional, and off without it |
| `tools` | folders in your home folder with programs that the tests need, such as `~/.pyenv/versions/3.12.4`. The worker may only read them. Optional |
| `setup` | installs what the tests need, before the worker starts, as the worker has no network. It runs without your logins, but **outside the walls**, see below |
| `merge` | `owner`: you merge. `auto`: hopper asks GitHub to merge once both of servo's checks and all other checks of the pull request, required or not, are green. What was not reviewed is left to you |

**Whatever `setup` runs belongs in `owner_files` of `servo.json`**: scripts, `package.json`, `pyproject.toml`, `setup.py`, a `Makefile`, the lockfile, and also `.venv` or
`node_modules`, as a committed one would be run. It runs on your computer, as you, on what main holds, the merged work of earlier workers included. This matters most
with `"merge": "auto"`, as then nobody has looked at that code. `-I` keeps Python from taking a `venv.py` or `pip.py` of the project for its own.

### Copilot as the worker

```json
"worker": "copilot",
"model": "gpt-6.1-sol",
"max_usd": 1.5
```

Each slice is then built by GitHub Copilot CLI, with the plan of the account that is logged in there. You need version 1.0.129 or later in your `PATH`, and to have logged in once with `copilot`.
If you installed it with npm, a worker has to find `node` too: if that lies in your home folder, name its folder in `tools`. Claude Code is then needed for servo's review, and for the plugins.

- **The model** has to be one that Copilot offers you, by its full name. `auto` is refused, as nobody could say then what built a slice.
- **The cost** is what Copilot reports: one credit is $0.01. `max_usd` is at least 0.30, as Copilot takes no lower limit. Near the limit, Copilot has the worker stop by itself. If the slice isn't done by then, the try has failed.
- **The walls are hopper's own.** Copilot's sandbox would leave too much open. All commands of the worker, and the `git` that Copilot runs by itself, start behind them: they reach no other
  computer, none of your files, and no login. Copilot's file tools run outside them. Only Copilot's own rules hold those to the clone.
- **Before each try, hopper tests the walls** with the real Copilot and no model. That is free and takes about ten seconds. If something gets through, or if that isn't known, no worker starts.
- **More is at stake than with Claude Code.** Copilot itself runs outside the walls, and its login is one for GitHub. If the worker got hold of it, it might do on GitHub what that login may do.
- **Two things stay open:** a command can list the names of all files on your computer, and it can change `.claude/`, `.mcp.json` and `.github/` in the clone. hopper never pushes a change to those.
- **What a worker meets:** Copilot refuses a command that names a path outside the clone, such as `/etc/hosts`, before it runs. The same command in a script runs, in the walls. So a worker can't run `jig lint` itself.
- `hosts` and `test_environment` don't work with it yet, and `/hopper:setup` doesn't offer it: that tries your tests behind Claude Code's walls.

`escalate` uses the same worker. [ADR-0010](https://github.com/ramboz/hopper/blob/main/docs/decisions/adr-0010-a-worker-may-be-copilot.md) has the reasons.

### Tests that start a server

A worker can't open a port, so tests that start a server on this computer fail behind the walls. `"local_servers": true` turns on Claude Code's one switch for that. It opens
more than the tests need: the worker may then reach **everything that listens on this computer**, such as databases, development servers and proxies that lead to the
internet, and it may listen on any address, also one that the local network reaches. If one of those programs reads files, runs commands or has a login, the worker can have it do so.
There is no finer setting. Leave it off unless the tests need it ([ADR-0006](https://github.com/ramboz/hopper/blob/main/docs/decisions/adr-0006-a-project-may-open-local-ports.md)).

### A `command` of your own, beside the worker

Some tests need a program that can't start behind the walls, such as the browsers of Playwright. Name a script of your project, and hopper runs it beside the worker for each try, in walls of its own:

```json
"local_servers": true,
"tools": ["~/.nvm/versions/node/v24.21.0", "~/.ai-pegboard/browsers"],
"test_environment": {"command": "scripts/test-environment.sh", "env": ["PW_TEST_CONNECT_WS_ENDPOINT"]}
```

The script starts what the tests need. Then it prints a line `NAME=value` for each name in `env`, then `ready`, and goes on until it is stopped. The worker's tests get those variables. The skill `/hopper:setup` brings
a script for Playwright, [playwright.sh](https://github.com/ramboz/hopper/blob/main/skills/setup/playwright.sh). With it, nothing in the tests has to change. But Playwright then takes its own browser, and drops an `executablePath` and `args` that a test sets, without a word. A test that calls `chromium.launch()` itself still fails, as that starts a browser behind the worker's walls.

For Puppeteer it brings [puppeteer.mjs](https://github.com/ramboz/hopper/blob/main/skills/setup/puppeteer.mjs), with `"env": ["PUPPETEER_EXECUTABLE_PATH", "TEST_BROWSER_PORT"]`. Copy it to `scripts/test-browser.mjs`, and put the path of your browser in it. It needs Chrome's headless shell, not the full Chrome, in a folder that `tools` names:

```sh
npx @puppeteer/browsers install chrome-headless-shell@147.0.7727.57 --path ~/.ai-pegboard/browsers
```

- **What a script can count on:** it starts in a copy of main, where `setup` has run, and can't write there. `HOME` and `TMPDIR` are a folder of its own. `PORT` is a port that is free. `PATH` has the system's folders and those in `tools`. It gets nothing else of your environment.
  It has 60 seconds. If it isn't ready by then, no worker starts, nothing is paid, and hopper says why.
- **What runs is what main holds,** not what the worker makes of it. So the script, and all that it runs or loads, belongs in `owner_files`.
- **What the walls hold:** it reaches this computer only, can't read your files or the worker's, writes in its own folder only, and starts only the system's programs, those in `tools` and those of the project. So what it needs has to lie in `tools`, and not in the folders of Homebrew.
- **What they don't hold:** a port may be open to the local network, if the script asks for that, or a page with a video call in a browser that it starts (WebRTC). Have it listen on `127.0.0.1`. While it runs, any program on this computer can use what it starts, other accounts included. The worker can have it do whatever it offers, inside the walls.
  A program that breaks out of the script's hands can go through the names of your files, though not read them. One that cuts all ties on purpose may stay after the try, inside the walls.
- **Tests can't reach pages on the internet** through it, also not if `hosts` names some.
- **Try the walls** after an update of macOS: `python3 bench/walls/run.py --command PATH` in a clone of hopper, with the path of a `chrome-headless-shell` as above. It takes a few minutes and costs nothing.

[ADR-0008](https://github.com/ramboz/hopper/blob/main/docs/decisions/adr-0008-the-project-starts-its-own-test-environment.md) has the reasons.

## Commands

Run hopper in a terminal. With the plugin installed, this line, once for your computer, lets the terminal know the command. It takes the newest version that you have installed, and keeps the Mac awake while hopper works:

```sh
echo 'hopper() { caffeinate -i "$(ls -t ~/.claude/plugins/cache/ai-pegboard-beta/hopper/*/bin/hopper | head -1)" "$@"; }' >> ~/.zshrc
```

Open a new terminal, and type the commands in your clone of the project. hopper finds the plugins of jig and servo by itself. Don't start a long run from a Claude session: Claude Code stops a command after a while.

| Command | What it does |
|---|---|
| `hopper run` | goes on with what was left, or builds the next slice |
| `hopper run --all` | builds one after the other until nothing can be started |
| `hopper status` | shows what is claimed, stopped or stuck and why, what is next, what was spent today, and what is missing on this computer: macOS, `jig`, `servo`, `gh`, or a Claude Code or Copilot that is new enough. `--json` has the same as data |
| `hopper --version` | says which version of hopper this is, in any folder |

The exit code is 0 when hopper did what it could, also if a slice is stuck, and 2 when it couldn't work: something isn't set up, no login, no network.

- **Where a slice stands** is its branch `hopper/<slice>` on GitHub. To have a slice tried again from the start, close its pull request and delete that branch. A pull request that you only
  close ends its slice.
- **If hopper is stopped or killed**, run it again. It goes on where it was. A try that was cut off counts, with its cap as the cost if that isn't known.
- **If a check doesn't end** within 60 minutes, the review gives no verdict, or GitHub refuses the merge, the pull request waits, and the next run asks again.
  If GitHub says that it conflicts with main, hopper says so, pays for no review, and takes the next slice.
- **If GitHub can't be reached** while hopper is at a slice, it takes the same step again, 5 times in all, 15 seconds apart, and then the slice waits for the next run. No worker and no review is paid twice for it.
  It waits at once if hopper was just claiming the slice, asking GitHub to run a job again, or looking at the other checks for a second run. And at the start of a run or between two slices, one failure still ends the run.
- **If GitHub says that a pull request is behind main**, hopper merges main into its branch, without running anything of your project, and has it checked and reviewed again. Of
  those that wait for you, each run does that for one, the first, and only if you can't merge another one yet: each merge puts the others behind again, and each review costs money.
  If main has moved a file that the worker changed, hopper leaves that to you, also when GitHub sees no conflict: GitHub's button "Update branch" would take the worker's change along to the
  new place, even into a workflow. So look at the result before you press it.
  It leaves alone what you have pushed to, what is stuck or stopped, and what you accepted without a review.
- **If GitHub ended a check without a verdict**, as `cancelled`, `timed_out`, `startup_failure` or `stale`, hopper asks it once to run the job again, and waits for
  that. If there is still no verdict, GitHub refuses, or the job ended in another way without one, such as `skipped`, the pull request waits: start it again on GitHub, then `hopper run`.
- **If a check is started again** after it passed, hopper waits for it again. It merges nothing whose check isn't green at that moment.
- **Other checks count too.** While one has failed or still runs, or GitHub doesn't say how they are, `status` names it and doesn't say `merge it`. With `"merge": "auto"` hopper merges only if all are
  green in two looks 15 seconds apart, and waits up to 60 minutes for one that runs. A failed check starts no new try: the next `hopper run` goes on once it has passed. A check that GitHub
  doesn't list yet, or a workflow that couldn't start, isn't seen.
- **If the whole run ends early**, by the day's limit or because something is wrong, it names each slice that it kept back, and why. The log has a line
  `ended` with the reason.
- **What it did and what it cost** is in `hopper/log.jsonl` in the project's `.git` folder. It stays on your computer.

## Honest limits

- **The walls are Claude Code's sandbox**, or hopper's own [around Copilot](#copilot-as-the-worker), tried on macOS. They are not a separate machine.
- **A worker can see the names of all files and folders on your computer**, which programs run, and the computer's serial number. Behind Copilot's walls it is only the names. Claude Code's sandbox leaves that open, and hopper can't close it. What is in the files stays
  closed, and so does what other programs were started with. A worker could put what it saw into a commit or the text of a pull request, or send it to one of your `hosts`.
- **A worker can't open a port** unless `local_servers` is on, and then it can also reach all that listens on your computer.
- **No browser starts behind the walls.** With `test_environment`, one runs beside the worker. No phone emulator works yet.
- **Good tests are up to you.** What neither your tests nor the review notices gets through.
- **The costs are those that Claude Code or Copilot reports.** With a Claude plan that is an estimate, not a bill.
- **The limit per day counts one computer.** Two computers have a limit each.
- **The work reaches GitHub before a person has seen it**, as a draft. In a public repo everyone can see it.
- **Several projects in one repo aren't supported yet.** hopper reads slices from `docs/specs/` only, and ignores jig's `.jig/projects`.
- **Only GitHub, only Claude Code or Copilot CLI as the worker, and only one repo at a time.**
- **It doesn't wake up by itself.** A scheduler has to start it.

## Read more

| Page | What it answers |
|---|---|
| [Vision](docs/product-vision.md) | Why hopper exists, and what it won't become |
| [Architecture](docs/architecture.md) | The way of a slice, the walls, the files |
| [ADR-0004](docs/decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) | Why hopper starts the worker itself |
| [ADR-0005](docs/decisions/adr-0005-a-stronger-model-after-two-tries.md) | Why a stronger model gets the later tries |
| [ADR-0006](docs/decisions/adr-0006-a-project-may-open-local-ports.md) | What it means to let workers open local ports |
| [ADR-0007](docs/decisions/adr-0007-a-test-environment-beside-the-worker.md) | Why a browser runs beside the worker, and what else could |
| [ADR-0010](docs/decisions/adr-0010-a-worker-may-be-copilot.md) | Why a worker may be Copilot, and why in walls of hopper's own |
| [AGENTS.md](AGENTS.md) | How to work on hopper |

License: [MIT](LICENSE).
