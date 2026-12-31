---
name: setup
description: Set a project on GitHub up so that hopper can have its slices built with nobody present and servo checks each pull request. Writes servo.json, hopper.json and the workflow, tries them for free, and adds branch rules only if the user wants them. Use when the user says "set this project up for hopper", "add servo to this repo" or "get this project ready for unattended work", or when hopper says "not set up".
---

# Set up a project for hopper and servo

hopper has a worker build approved slices. servo checks each pull request by the rules on the main branch. Both read their settings from there.
"Main" below is the default branch, whatever its name: put that name where a command says `MAIN`. Ask before you change a file or a setting that exists.
Push, open a pull request and change anything on GitHub only after the user has said yes to that step.

## 1. Look, and change nothing

- The computer: `uname` says Darwin, `servo --version` and `hopper --version` are new enough (see below; servo is a command `servo` in the `PATH`, or else `bin/servo` of the plugin `servo`, version 1 or later, and either will do), `gh auth status` has a login that may push to this project, and `claude plugin list` has
  exactly one of `jig`, version 3 or later, and `jig-lean`, its older name, and doesn't have `jig-v3`, jig 2 (`jig` before version 3), `servo-v1` or a `servo` before version 1 enabled here. Say what is missing, or how to turn the old one off for this project
  (`claude plugin disable NAME --scope local`), and stop. If the project's own committed `.claude/settings.json` enables it, that is the user's file: say what
  to change in it, ask, and go on if they say so.
- The plugin `servo` of a version before 1, and `servo-v1`, are the old servo. Turning an old one off is enough for whoever has `jig-lean`, or servo as a command in the `PATH`. But jig 2 has the same name and marketplace as the
  new `jig`, and so has `servo` before version 1 as the new plugin `servo`. So whoever wants the new plugin has to remove the old marketplace first, which takes the old plugin out of all of their projects. Say that, and leave it to them.
- **servo has to be `1.0.0-beta.7` or later, and hopper `0.2.0-beta.2` or later.** servo `1.0.0-rc.1` is too old: it came before the betas. If one is older, say so and stop: servo would set a status
  that the branch rules don't ask for, and hopper would wait for a check that never comes. A clone of hopper that isn't of a release says `0.1.2`: the user takes the newest beta from its releases instead.
- The project: language, package manager and lockfile, the commands for tests and linter, the folders of tests and docs, `.gitignore`, the workflows,
  `CODEOWNERS`, `AGENTS.md`, `CLAUDE.md`, and any `servo.json`, `hopper.json`, `acceptance/` or `docs/specs/`. Run the tests once: they have to pass on main.
- The other workflows run on hopper's pull requests too. That is fine. Only look whether one would be red on all of them, such as a check of titles: hopper's are
  `feat(<folder of the spec, without its number>): … (001-01)`, or `fix(…): …`.
- GitHub: `gh repo view --json nameWithOwner,defaultBranchRef,visibility`, `gh api repos/OWNER/REPO/rulesets`, and
  `gh api repos/OWNER/REPO/branches/MAIN/protection` (404 means none).

If the three files of step 2 are on main already, go on with what is left, such as step 5. Look at the workflow there: an older project has the job `servo`, and keeps its names. Steps 4 and 5 say what that changes.

Say it plainly, and stop, if the project doesn't fit:

| What | Why |
|---|---|
| no tests that one command runs, or they fail today | nothing holds a worker to what is right |
| not on github.com, or not on a Mac | servo runs in GitHub Actions, and the walls around a worker were tried on macOS only |
| several projects in one repo, each with its own specs | hopper reads `docs/specs/` at the top only |
| most tests need a login, a database, Docker or the internet | a worker has none of these |
| tests that run on a Mac only, or packages that need a login to install | servo's job is on Ubuntu and has no login |

**If only some tests can't run behind the walls**, because they need one of these, `ps`, or `/tmp` itself (`$TMPDIR` works), the user decides. What works: have
such a test try what it needs, skip itself only where that fails, and say so in the skip's reason. Those that need a port, `ps` or `/tmp` still run in servo's job on GitHub.

**If tests start a server on a local port**, a worker can't run them unless `local_servers` is on. Leave it off. Turn it on only if the tests need it and the user says yes
after reading what it opens: the worker can then reach **everything that listens on this computer**, such as databases, development servers and proxies that lead to
the internet, and it can listen on any address, also one that the local network reaches. If one of those programs reads files, runs commands or has a login, the worker can have it do so.
Without it, use the skip above.

Tell the user, but go on: a rule that asks for approvals (the pull requests come from their own login, and nobody can approve their own), and a private
repo on a free plan (GitHub has no branch rules there, so servo is advice). Slices on main that are `ready` and have `tests:` would be built.

## 2. Write the files

Leave alone what the user hasn't committed. Fetch, and make the branch `setup/hopper` from `origin/MAIN`, with these three files. **`servo.json`**, here for Python:

```json
{
  "setup": "python3 -I -m venv .venv && .venv/bin/python -I -m pip install -q -e '.[dev]'",
  "checks": {
    "unit": ".venv/bin/pytest -q tests",
    "lint": ".venv/bin/ruff check --no-respect-gitignore . --extend-exclude acceptance"
  },
  "run_tests": ".venv/bin/pytest -q --junitxml={report} {files}",
  "owner_files": ["servo.json", "hopper.json", "acceptance/**", ".github/**", "**/.claude/**", "**/.mcp.json", "**/pyproject.toml", "**/conftest.py",
    "**/pyvenv.cfg", "**/pytest.ini", "**/.pytest.ini", "**/pytest.toml", "**/.pytest.toml", "**/setup.cfg", "**/tox.ini", "**/ruff.toml", "**/.ruff.toml", "**/.ignore", "setup.py", ".venv", "pytest.py", "pytest/**",
    "**/sitecustomize.py", "**/*.dist-info/**", "**/*.egg-info/**"],
  "docs": ["docs/**", "*.md"],
  "tests": ["tests/**"],
  "owners": ["the login that `gh api user --jq .login` prints"],
  "workers": ["hopper/**"],
  "timeout_minutes": 10,
  "review": {"model": "claude-sonnet-5-6", "max_usd": 0.5, "rounds": 4}
}
```

- **`setup`** installs all that the checks need, from the lockfile if there is one, on this Mac and on Ubuntu, without a login. With uv:
  `python3 -I -m venv .venv && .venv/bin/python -I -m pip install -q uv && .venv/bin/uv sync -q --frozen --inexact`, and `--extra dev` if `dev` is an optional
  extra. With npm: `npm ci`. Keep the `-I`: without it, Python would take a `venv.py` or `pip.py` of the project for its own.
- **`checks`** are the project's own, by their path (`.venv/bin/…`, `node_modules/.bin/…`): `npx` and `uv run` may go to the network. **None may look at
  `acceptance/`**, no linter or type checker either, as it has tests for what isn't built yet: with two planned slices, the first could never pass. Plain `npm test`,
  `node --test` or `pytest` often do. If the project's own test command or another workflow would run them, offer to change that.
- **`run_tests`** runs one file, `{files}`, and writes a JUnit report to `{report}`. The runner's own settings have to find files in `acceptance/`.
- **Run pytest as the program `.venv/bin/pytest`, with pip and with uv, never as `python -m pytest`.** The module form looks in the project's folder first,
  so a new file `pluggy.py` there is loaded instead of a part of pytest and can report every test as passed.
- **Tests that import the project** then need one of the ways in the table below. `pyproject.toml` is the user's file: offer the change. Install the project if you
  can: with `pythonpath`, a new file such as `readline.py` in its folder is still loaded instead of Python's own. **Neither closes the gap for good.** The check doesn't
  stop code that is written to deceive it. The review and the owner are there for that.
- **`owner_files`** is all that can change how the tests run or what counts, such as `pyproject.toml`, which holds `pythonpath`. No worker may change these,
  and nobody together with code.
  `.claude/` and `.mcp.json` hold what Claude Code loads and runs for whoever opens the project: hooks, servers and permissions. hopper refuses a worker's change there, but a file
  that main moves there while a pull request is open can take the worker's change along, and only servo sees that. The cost: the user changes them in a pull request without code.
  A file `pyvenv.cfg` has pytest leave its folder out, and a file `.ignore` has ruff leave out what it names, in any folder. A `.gitignore` does that to ruff too,
  but workers change it for good reasons, so it isn't in the list: `lint` has `--no-respect-gitignore`, with which ruff goes by neither file. `.ignore` stays in the list for projects that call
  ruff without the option. The cost: ruff then also reads Python files that git ignores, such as generated ones. `.venv`, `venv`, `dist` and `node_modules` it leaves out
  anyway, and other folders can go into `extend-exclude` of ruff's settings, which are the owner's.
  **Whatever `setup` runs belongs here too**: scripts, `setup.py`, a `Makefile`, the lockfile, `requirements.txt`, `uv.toml`, a build backend in the project, and `.venv`,
  as a committed one would be run. So do the project's scripts that `checks` call, or a worker could have them say that all is well.
  hopper runs `setup` on the user's Mac, as the user and outside the walls, on what main holds, the merged work of earlier workers included.
  With `"merge": "auto"` nobody has looked at that code. Tell the user this before they choose `auto`.
- **`review`**: `rounds` is how many failed reviews a pull request may have. hopper gives a slice four tries with the settings below, so it has to be 4: with fewer, hopper
  doesn't start. servo may ask twice for a review, so each costs at most twice its `max_usd`.
- **`tests`** and **`docs`** are the project's folders. Take `**/*.test.*` if tests lie beside the code. Specs and decisions stay in `docs/`.

| Python project | What its tests need to import it |
|---|---|
| in a folder `src` | `-e`, as above |
| a package beside `tests/` | `-e`, and `include = ["app*"]` under `[tool.setuptools.packages.find]`. Without it, setuptools finds `acceptance` too, and stops |
| single files, such as `app.py` | `-e`, and `py-modules = ["app"]` with all of them under `[tool.setuptools]`. Without it, setuptools finds only `acceptance` |
| not to be installed, or without `pyproject.toml` | `pythonpath = ["."]` under `[tool.pytest.ini_options]`, and in `setup` the packages by name: `pytest ruff` in place of `-e '.[dev]'` |

`-e` and `uv sync` need a `[build-system]` in `pyproject.toml`: `requires = ["setuptools"]` and `build-backend = "setuptools.build_meta"`. Without it, uv doesn't install the
project, and pip puts the project's folder on Python's path during `setup`, which runs outside the walls. Without an extra `dev`, write `-e . pytest ruff`.
After a change to `pyproject.toml`, run `uv lock` if there is a `uv.lock`, or `uv sync --frozen` goes by the old one.

**A change to the packaging must not change what the project ships.** `packages = ["app"]`, say, leaves `app.core` out. `-e` hides that, and step 3 doesn't see it. So build
the wheel of main, and then one with the change and a file `acceptance/test_x.py` (`python3 -I -m pip wheel --no-deps -w FOLDER .`, in copies of the project).
`unzip -l` has to list the same files in both: subpackages, single modules and data files. If main's settings
name the packages already, or use another builder than setuptools, leave them as they are.

| Node | `run_tests` | A check that leaves `acceptance/` alone |
|---|---|---|
| node --test | `node --test --test-reporter=junit --test-reporter-destination={report} {files}` | `node --test 'test/**/*.test.js'` |
| vitest | `node_modules/.bin/vitest run --reporter=junit --outputFile={report} {files}` | `node_modules/.bin/vitest run --exclude 'acceptance/**'` |
| jest | `JEST_JUNIT_OUTPUT_FILE={report} node_modules/.bin/jest {files} --reporters=jest-junit` | `node_modules/.bin/jest --testPathIgnorePatterns /node_modules/ /acceptance/` |

jest needs the package `jest-junit`: add ` && npm install --no-save jest-junit@16` to `setup` if the project doesn't have it. For Node, `owner_files` has, in
place of the Python ones: `package.json`, the lockfile, `.npmrc`, `node_modules`, `binding.gyp`, the scripts that `npm ci` runs, `tsconfig*.json`, and the
settings of the runner, of babel and of the linter (`vitest.config.*`, `vite.config.*`, `jest.config.*`, `babel.config.*`, `.babelrc*`, `eslint.config.*`), each with `**/` in front: the settings
nearest to a test win. ESLint: `--ignore-pattern 'acceptance/**'`.

**`hopper.json`**. `max_usd` caps one try. A slice gets two tries with `model`, and if both fail, two more with the model and the cap of `escalate`, each with a review.
So with these numbers a slice costs at most $13: $9 for the tries and $4 for the reviews. Most need one or two tries. `max_usd_per_day` holds first: a slice that would go
over it waits for the next day. Tell the user both numbers.

```json
{
  "model": "claude-sonnet-5-6",
  "max_usd": 1.5,
  "escalate": {"model": "claude-opus-5-6", "max_usd": 3},
  "max_usd_per_day": 10,
  "minutes": 30,
  "hosts": [],
  "local_servers": false,
  "setup": "the same as in servo.json",
  "merge": "owner"
}
```

Why two models: in our demo, `claude-sonnet-5-6` got four of six slices merged and left two stuck after several tries. `claude-opus-5-6` got those two merged, for about $0.70
a try instead of $0.25. That is a hint from one project. Without `escalate`, a slice gets two tries, and `rounds` may be left out.

**`AGENTS.md` and `CLAUDE.md`** go into the worker's prompt, so the test commands in them have to work behind the walls: `.venv/bin/…`, not `uvx` or the system's
pytest. Offer to correct them, in a pull request of its own if `owner_files` names them.

**If tests need a program that can't start behind the walls,** such as the browsers of Playwright, offer a `command` in `test_environment`: a script of the project that hopper runs beside the worker. Without it the worker can't run
those tests, and servo's check on GitHub is the first to see them, which is fine for a few. Have the user read what it opens, in the README of hopper under
[A command of your own](https://github.com/ramboz/hopper#a-command-of-your-own-beside-the-worker), and turn it on only after they say yes. Then:
- For Playwright, copy `playwright.sh` from this folder to `scripts/test-environment.sh` in the project, keep its right to be run, and have the user install the browsers as it says and name their folder in it.
- In `hopper.json` it needs `"local_servers": true`, the folders of Node and of the browsers in `tools`, and `"test_environment": {"command": "scripts/test-environment.sh", "env": ["PW_TEST_CONNECT_WS_ENDPOINT"]}`.
- Put the script and all that it runs or loads in `owner_files`: with Playwright, `package.json` and the lockfile.
- Tests that must reach the internet, an Android emulator or Apple's simulator can't use it. Leave those to GitHub. Step 3 runs the checks with it.

**If tests start a browser with Puppeteer,** or with anything else that takes the path of one from a variable, none starts behind the walls. Ask for `test_environment` only if the tests start a browser. Without it
the worker can't run those tests, and servo's check on GitHub is the first to see them, which is fine for a few. Have the user read what it opens, in the README of hopper under
[Tests that need a browser](https://github.com/ramboz/hopper#tests-that-need-a-browser), and turn it on only after they say yes. It needs `"local_servers": true` as well, Chrome's headless shell in their home folder, which they
install themselves with the command there, and tests that reach no page on the internet. Take the variable that the project's tests read for `env`. Step 3 then runs the checks with it.

A worker reaches no program in the user's home folder. If the project's Python or Node is from pyenv, nvm or uv (`python3 -c 'import sys; print(sys.base_prefix)'`,
`node -p process.execPath`), either one in `/opt/homebrew` or `/usr/local` will do, or name the folder of that version: `"tools": ["~/.pyenv/versions/3.12.4"]`,
`["~/.nvm/versions/node/v22.11.0"]`, or a folder in `~/.local/share/uv/python`. The worker has no network, so `setup` installs everything before it starts. A
slice that needs a new package has to wait until the user has added it. Whatever `setup` makes has to be in `.gitignore`: `.venv/`, `node_modules/`, `*.egg-info/`.

**`.github/workflows/servo.yml`** is a copy of `${CLAUDE_PLUGIN_ROOT}/skills/setup/servo.yml`, with the project's Python version. For Node, put
`actions/setup-node@v6` with `node-version` in its place. Change nothing else: no secret, no further right, no step in the job `unclaimed`.
It names servo by a commit, so that a change to servo can't change how this project is judged. For a newer servo, the user puts the new commit in both lines, in a pull request of its own.

## 3. Try them, for free

Commit on the branch. Write an acceptance test in a temporary folder that uses something of the project and asserts that a file `pretend.txt` is in the current
folder, so that it fails without that file. Then run this with the name that the test would have, such as `acceptance/999-01.test.js`, in the background:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/skills/setup/prove.py" setup/hopper acceptance/test_999_01.py /path/to/that/test
```

The name needs the 01: beside it comes a test 02 that always fails, of a slice that isn't built yet, so a check that looks into `acceptance/` is found out.
In copies, it has a pretend slice judged by `servo check --static`, by a full `servo check`, and by one that has to fail. Then it runs `setup` as hopper does, and
each check and the acceptance test behind the walls of a worker. No model is asked. It ends with "All is well.", or says what is wrong: correct that and run it again. Don't go on without it.

It runs the project's tests three times, and says what it is doing and how long each part took. If they are slow, `pytest-xdist` helps (add it to the project, and
`-n 4` to the commands). `timeout_minutes` in `servo.json` is for each command, and `minutes` in `hopper.json` for a whole try, in which a worker runs the tests more than
once. A single command of a worker ends after 10 minutes, whatever the settings say, so split a slower suite into several `checks`.

## 4. The pull request

Show the user all that you changed, and what each check does. If they say yes, push the branch and open a pull request. **Its check `servo-tests-and-rules` fails with "not set up"**,
as main has no `servo.json` yet. That is right this once, and the user merges it. Then offer a trial on GitHub, as Ubuntu isn't this Mac: a branch from
the new `origin/MAIN` that only adds `servo-trial.txt`, and a pull request to `MAIN`. `servo-tests-and-rules` has to pass, with the checks in its log, and
`servo-code-review` has to say "not reviewed, nothing claimed". If the workflow on main has the job `servo`, the two are called `servo` and `servo-review`. Then close it and delete its branch. If it fails, correct the files first, in another pull request.

## 5. Branch rules, only after a clear yes

Before you ask, show the commands, with the names filled in, and the file `ruleset.json`, and say what they do: **nobody can go around them, the user
included.** No more pushes to main, only pull requests, and each merges only when `servo-tests-and-rules` and `servo-code-review` are green
and it is up to date with main. hopper brings its own pull requests up to date, one in each run, and each costs
another review. This
also holds for pull requests that are open now, for release and dependency bots, and in a hurry. Without them servo is advice, which is fine to begin
with. If there are rules already, show how the two add up.

**If the workflow on main has the job `servo`,** the rules have to ask for `servo` and `servo-review`: the new names would never come, and nothing could be merged. Put these two in place of
the new ones in a copy of `ruleset.json`, in a temporary folder, show that copy, and use it in the first command.

```sh
gh api -X POST repos/OWNER/REPO/rulesets --input "${CLAUDE_PLUGIN_ROOT}/skills/setup/ruleset.json"
gh label create stuck --color b60205 --description "All tries failed. The owner decides"
gh label create decision --color fbca04 --description "Goes against a decision. The owner decides"
gh api -X PATCH repos/OWNER/REPO --input - <<'EOF'
{"security_and_analysis": {"secret_scanning": {"status": "enabled"}, "secret_scanning_push_protection": {"status": "enabled"}}}
EOF
```

The last one has GitHub refuse a push with a token it knows. It is free for public repos. To take the rules away: `gh api repos/OWNER/REPO/rulesets` shows the id, and
`gh api -X DELETE repos/OWNER/REPO/rulesets/ID` removes them.

## 6. Say what comes next

Say what was set up, what wasn't and why. Next is a plan: the `spec` skill of jig writes slices and their acceptance tests, and merging it is the approval. Then
`hopper run` builds the first slice, for at most the `max_usd` of each try, and the reviews. Don't start it yourself.
