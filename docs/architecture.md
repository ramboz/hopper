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

### The browser's walls

A project may have a browser beside its worker ([ADR-0007](decisions/adr-0007-a-test-environment-beside-the-worker.md)), as none starts behind the worker's walls. hopper starts a helper for each try. The tests find
a small script where they look for a browser. It asks the helper, over a local port and with a key of this try, and the helper starts the browser that `hopper.json` names. The browser
ends when the script does, and all of it when the try or hopper does.

| The browser must not | What stops it |
|---|---|
| reach another computer | its own `sandbox-exec` walls, which are closed unless something is named |
| read or write your files, or the worker's | the same: it reads the system's libraries and fonts, its program and its own folder, and writes in that folder |
| see your other programs, their environment or connections | the same: macOS leaves this open unless it is named, so all ways that we know of are |
| go through the names of your files | nothing, once it is broken: Chrome doesn't start without the call that tells them. A page can't, and a worker can without a browser |
| start another program, or use the Keychain or the clipboard | the same: only what lies in its program's folder, and only services with Chromium's name |
| be started in another way | the helper takes options from a list, and chooses the port and the folder itself |
| keep hopper from stopping the worker | the helper is a process of its own, and hopper ends it with the worker |
| open a port that the local network reaches | nothing, as with `local_servers`. Chrome's own port is a local one, but a page with WebRTC makes it open others: in these walls, macOS doesn't tell the two apart |

`bench/walls/` tries to break out, with planted secrets, also with `local_servers` on, with `--browser` from the browser too, and with `--command` from a project's command. [status.md](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md) has its last result.

## Files

| File | Where | What |
|---|---|---|
| `hopper.json` | the project's root, read from main | model, cap per try, a stronger model for later tries, limit per day, minutes, hosts, local servers, test environment, set-up command, merge |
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
| `hopper/beside.py` | a command of the project beside a worker: its watcher and its walls |
| `hopper/browser.py` | the browser beside a worker: its helper, its walls and the script in its place |
| `hopper/log.py` | the log, the day's limit, and where a slice is |
| `bench/walls/` | the attempts to break out |
| `bench/lean/` | the comparison of 2026-12-25 that led to the lean version |
| `tests/` | tests with pytest |
| `skills/`, `scripts/` | the skills `hopper` and `setup`, and the scripts that package and release |
| `hosts/` | generated from `hopper/` and `skills/`; never edited by hand |

Python 3.9 or later with only the standard library, plus `git`, `gh`, `claude` and `servo`. `hopper/` has at most 1850 lines, without empty ones.

Which decisions hold is in [decisions.md](lean/decisions.md).
