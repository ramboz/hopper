# Architecture: hopper

hopper is one of four small tools that share files, git and GitHub, never code. [jig's architecture page](https://github.com/ramboz/jig/blob/v3-lean/docs/architecture.md)
has the picture of all four. What has been tried for real is in
[status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md).

## The way of a slice

| | Step | Who |
|---|---|---|
| 1 | The owner merges a plan: a slice with `status: ready` and `tests:`, and those tests | owner |
| 2 | Take the first ready slice that nobody has claimed, and claim it by pushing `hopper/<slice>` | hopper |
| 3 | Make a separate clone, with main as a local branch but no remote and no login, and start the worker in it | hopper |
| 4 | Build, commit and set the slice to `done`. Or stop, and add a proposed decision that says why | worker |
| 5 | Take the commits over. Refuse secrets, changes to the owner's files, and changes to `.claude/`, `.mcp.json`, `.github/`, `servo.json` or `hopper.json`. Then push, and open a draft pull request. Its text is the worker's last message, marked as unchecked, with what could hide, load, close or order something taken out of effect. Without a usable message it shows how the slice or the decision begins | hopper |
| 6 | Run the check `servo-tests-and-rules` on GitHub, or `servo` in an older project. When it passes, hopper calls `servo review`, which sets `servo-code-review`, or `servo-review` there | servo |
| 7 | If either fails, start a second worker with the reasons. If that fails too and `hopper.json` has `escalate`, that stronger model gets two more tries. After the last one, label the pull request `stuck` and go on | hopper |
| 8 | Merge. Only with `"merge": "auto"` on main does hopper ask GitHub to do it once both are green, and so are all other checks of the pull request, required or not, in two looks at least 15 seconds apart. `status` and the end of `run` ask for those checks too, and don't say `merge it` unless all are green | owner |

[Spec 004](specs/004-unattended-run/spec.md) has the exact rules: what counts as the next slice, what is refused, and what happens when hopper is killed halfway.

Each step ends with a line in the log, and the next step is found from there. So a run goes on where a killed one was, on the same computer. A claim that the
log doesn't know is another computer's, and is left alone.

Before the review and right before the merge, hopper asks for servo's check again, as somebody may have started it once more. If GitHub ended its job without a
verdict (`cancelled`, `timed_out`, `startup_failure` or `stale`), hopper asks it once for each commit to run the job again, and notes that in the log before it asks, so that a kill
doesn't have it ask twice. The review holds the lock of its slice, so
if hopper is killed, no other hopper pays for a second one beside it. If GitHub says that the pull request is behind main, hopper merges main into it, in a repository without settings,
so that no merge driver or hook runs, and goes back to step 6. A file that one side moved and the other changed is a conflict, which the owner solves: git
before 2.50 would take the change along to the new place, so hopper compares the result with both sides. The log then has a line `taken` with `base`, main's commit: what came from there isn't the worker's work. A run that ends early leaves the line `{"what": "ended", "slice": null, "reason": …}` in the log.

## The walls

The worker may run any command in its own copy, so what holds it has to be outside. [ADR-0004](decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) has the reasons.

| The worker must not | What stops it |
|---|---|
| read your logins, keys or other files | Claude Code's sandbox for commands, and rules that hold the file tools to the clone |
| reach a host that isn't listed | the sandbox; `hosts` in `hopper.json` is empty by default. With `local_servers`, a proxy on this computer gets around it |
| reach what listens on this computer, or open a port | the sandbox, unless the project turns on `local_servers`, which opens both, also to the local network ([ADR-0006](decisions/adr-0006-a-project-may-open-local-ports.md)) |
| push, or open or merge a pull request | its clone has no remote, and it has no login |
| run your hooks, servers, connectors or memory | it starts without your settings |
| change its own rules | the project's own `.claude/` and `.mcp.json` are not loaded, and a change to them is never pushed |
| spend or run without end | a cap in dollars and a time limit for each try, and a limit for each day |
| get out by asking | what isn't allowed is refused, not asked. Never `bypassPermissions`, and no start without the sandbox |

The other side of the wall is hopper, which runs with your login. It treats the clone as hostile: it runs nothing from it, git hooks and git config
included. The one exception is `setup`, which runs before the worker does, outside the walls and without logins. It works on what main
holds, the merged work of earlier workers included, so whatever it runs belongs in `owner_files`.

### The walls around Copilot

With `"worker": "copilot"` in `hopper.json`, Copilot CLI builds ([ADR-0010](decisions/adr-0010-a-worker-may-be-copilot.md)). Its own sandbox leaves too much open, so it is off, and hopper puts two of its programs in `sandbox-exec` walls:
its shell, and the `git` that it runs by itself, with the settings of whatever repository lies in the project. The table above holds here too, but other things see to it:

| The worker must not | What stops it with Copilot |
|---|---|
| read your logins, keys or other files | hopper's walls for commands. For the file tools only Copilot's rules, as those run outside |
| reach a host, or what listens on this computer | the walls: the network is shut. `local_servers` opens this computer's ports only, and not to the local network |
| use Copilot's login, which is one for GitHub | the walls: no command reaches the Keychain, Copilot's home or its process |
| have Copilot start something | it has no tool for the web, GitHub or other agents, and it starts no hook or server of a folder that it wasn't told to trust |
| have `git` start something | `git` runs in the walls, and a command can't replace `.git` or change its settings or hooks |
| stop at its limit and look finished | hopper reads that from Copilot's output, and says so if the slice isn't done |

Before each try, `hold` in `hopper/copilot.py` starts the real Copilot with a stand-in for the model, and has a command, a file tool and a program of `git` try to get at a word outside. Without a clear no to each, no worker starts.

### The walls of a project's `command`

A project may name a script that starts what its tests need ([ADR-0008](decisions/adr-0008-the-project-starts-its-own-test-environment.md)). For each try, hopper makes a second copy of main, sets it up, and starts a watcher. The watcher runs the script there, in walls of its own, with
`HOME`, `TMPDIR`, `PATH` and a free `PORT`. It hands on the names in `env` once the script says `ready`, reads and drops all that comes later, and ends it all when the try or hopper does.

| The command must not | What stops it |
|---|---|
| reach another computer, or ask for the address of a name | its own `sandbox-exec` walls, which are closed unless something is named |
| read or write your files, or the worker's | the same: it reads the system's libraries and small programs, `/etc/hosts`, the folders in `tools` and its copy of main, and writes in its own folder. What it needs can't lie in a folder of Homebrew |
| see your other programs, their environment or connections, or use the Keychain or the clipboard | the same: all ways that we know of are closed by name |
| be what the worker made of it | it runs from the copy of main, which the worker can't read or change |
| steer Claude Code, which runs outside the walls | only the names in main's `env` are handed on, and those that steer a program are refused |
| keep hopper from stopping the worker | the watcher is a process of its own, and hopper ends it with the worker |
| open a port to the local network, or be used by any program on this computer | nothing, as with `local_servers` |
| go through the names of your files, or stay after the try if it cuts all ties on purpose | nothing, but it stays in the walls |

`bench/walls/` tries to break out, with planted secrets, also with `local_servers` on, with `--copilot` from Copilot, and with `--command` from a project's command and a browser that it starts. [status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md) has its last result.

## Files

| File | Where | What |
|---|---|---|
| `hopper.json` | the project's root, read from main | worker, model, cap per try, a stronger model for later tries, limit per day, minutes, hosts, local servers, test environment, set-up command, merge |
| `servo.json` | the project's root, read from main | servo's rules, the owner's files among them |
| slices and decisions | as jig writes them | what is ready and what has been decided |
| hopper's log | the project's shared `.git` folder | one line per event, with its cost. Never committed. gauge reads it |

## Code in this repo

| Folder | What |
|---|---|
| `hopper/run.py` | the way of a slice, one method for each step, and `status` |
| `hopper/project.py` | what main says, the claims, and GitHub |
| `hopper/worker.py` | the clone, running a worker and stopping all it started, taking its commits over |
| `hopper/walls.py` | the command that starts a worker behind the walls |
| `hopper/copilot.py` | the same for Copilot: its walls, their trial before each try, and how a run ended |
| `hopper/beside.py` | a command of the project beside a worker: its watcher and its walls |
| `hopper/log.py` | the log, the day's limit, and where a slice is |
| `bench/walls/` | the attempts to break out |
| `bench/lean/` | the comparison of 2026-12-25 that led to the lean version |
| `tests/` | tests with pytest |
| `skills/`, `scripts/` | the skills `hopper` and `setup`, and the scripts that package and release |
| `hosts/` | generated from `hopper/` and `skills/`; never edited by hand |

Python 3.9 or later with only the standard library, plus `git`, `gh`, `servo`, and `claude` or `copilot`. `hopper/` has at most 1850 lines, without empty ones.

Which decisions hold is in [decisions.md](lean/decisions.md).
