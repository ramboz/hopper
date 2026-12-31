---
status: done
tests: acceptance/test_011_01.py
---

# 011-01: A command of the project

A project names a command in `hopper.json`. For each try, hopper starts it beside the worker and in walls. The worker's tests then find what the command has started.

```json
"local_servers": true,
"tools": ["~/.nvm/versions/node/v24.21.0", "~/.ai-pegboard/browsers"],
"test_environment": {"command": "scripts/test-environment.sh", "env": ["PW_TEST_CONNECT_WS_ENDPOINT"]}
```

The script starts what the tests need, prints one `NAME=value` in a line for each name in `env`, then `ready`, and goes on until it is stopped.

## Acceptance Criteria

1. **The setting.** `test_environment` may have a `command`, which is a text. `env` lists the names that it may hand on. Refused by name, as other wrong settings are: a command that is empty, one without
   `"local_servers": true`, one beside `browser`, and in `env` a name that isn't made of capital letters, digits and `_`, one that hopper sets for a worker, such as `PATH`, and one that steers Claude Code, a shell, a language or a proxy: `ANTHROPIC_*`, `CLAUDE_*`, `NODE_*`,
   `BUN_*`, `PYTHON*`, `DYLD_*`, `GIT_*`, `BASH_ENV`, `ENV` and `*_PROXY`. Without a command, all is as today.
2. **What runs is main's.** The command runs in a copy of main as it is when this try starts, the same commit that `hopper.json` was read from, after `setup` has run there too. So a script that the owner mends counts from the next try on. Whatever the worker does to the script, or to a
   package in its own clone, the running command and a later try don't use it. The worker can neither read nor change that copy, the command's own folder, or the file with its walls.
3. **What the command gets, and what the worker gets.** The command starts in the copy of main, where it can't write. Its environment has `HOME` and `TMPDIR`, both its own folder, `PATH` with the system's folders and those in `tools`, and a free port in `PORT`, and nothing else. The worker gets each name in
   `env` with the value that was printed before `ready`. Any other line is ignored. If a name in `env` wasn't printed, the command isn't ready.
4. **If it doesn't get ready:** it ends, or `ready` hasn't come after 60 seconds. Then no worker is started and nothing is paid, the try doesn't count, and hopper says so with the last line of the command's errors.
   If `sandbox-exec` or a folder in `tools` is missing, or the command's file isn't on main, `hopper run` says so before it claims anything, and `hopper status` under `missing`.
5. **While the worker runs,** what the command prints after `ready` is thrown away, however much it is. If the command ends, the worker goes on, and hopper says so in its output and in the pull request. Whatever the worker or the command sends, the time limit and the stopping of the worker work as
   they do today.
6. **The end.** When a try ends, no process is left within ten seconds that is in the command's family, its group or its folder, also if the command itself has ended before. Then its folders go. That holds if the worker ends, at the time limit, after Ctrl-C and if hopper is killed with SIGKILL.
   If hopper and what watches the command are both killed, the next `hopper run` clears up. A program that cuts all ties on purpose may stay, inside the walls, and the README says so.
7. **The walls.** The command, and all that it starts, must not:

   | It must not | Tried with |
   |---|---|
   | reach another computer, by its name or its number, also not by asking for the address of a name | a page, and a program |
   | read a file in the owner's home, apart from the folders in `tools`, or the worker's clone, another program's temporary files, `/Applications` or `/Library` | the same |
   | write outside its own folder | the same |
   | start a program that lies outside the system's own, `tools` and its copy of main | a program |
   | open or steer an app, or use the clipboard or the keychain | the same |
   | see other programs or their connections, also by asking the system directly | a program |
   | see a variable of the owner's environment | a program |

   It may reach this computer, `localhost` by name too.
8. **`bench/walls` tries all of 7** with `--command`, and ends with 1 if one attempt got through, wasn't tried, or fails without walls as well.
9. **It is said.** Each try, and each pull request of hopper, names the command that ran beside the worker.
10. **Setting up.** `prove.py` runs the project's checks with the command, for free. The skill `setup` offers it if tests need something that can't start behind the walls, brings a script for Playwright that listens on this computer only, puts the script and all that it runs or loads in `owner_files`, and turns it on only after the
    owner has read what it opens. The README and `docs/architecture.md` say what a script can count on, what the walls hold and what they don't: a port may be open to the local network if the script
    asks for that, and any program on this computer can use what the command starts. They also say that what the command needs has to lie in `tools`, so not in Homebrew's folders.
11. **Seen in a real project:** the browser tests of one project with Playwright pass from inside a worker's walls, with no change in those tests.

## What the tests settle

The criteria leave these open, and `acceptance/test_011_01.py` needs one answer.

- The command starts in the top folder of its copy of main. Its file can be run as it is, and its first line says with what program.
- `command` may have arguments. It is split as a shell does it, but no shell runs it, so `$HOME` stays as it is. The first word is the file.
- The walls lie in a file, which `sandbox-exec` gets with `-f`. The command's own folder lies beside the worker's `clone`.
- If the command ends before the worker, hopper writes `scripts/test-environment.sh has ended`, with the project's own command, in its output and in the pull request.
- The script for Playwright is a file for `/bin/bash` in `skills/setup/`, which can be run, in each package in `hosts/` too. `scripts/build_host_packages.py` takes that right away today, so it has to change.
- The README and `docs/architecture.md` each say it in a section with `` `command` `` in its heading.
- One test uses the real walls, and only a Mac runs it. GitHub skips it, so whoever builds the slice says in the pull request that it passed.

The tests can't show criteria 8 and 11. Those need `bench/walls` and a real project.

## Known from the trial

Facts to build on, not criteria. Tried on 2026-12-30 with macOS 27.2, Node 24.21 and Playwright 1.61.1.

- **Playwright needs no change in the tests.** `playwright run-server --port N --host 127.0.0.1` beside the worker and the variable `PW_TEST_CONNECT_WS_ENDPOINT` are enough. The server drops an `executablePath` and any `args` that the tests ask for, without a word, and takes its own browser. Tests that need such options would run without them.
- **Playwright keeps its browsers in `~/Library/Caches`,** which `tools` refuses, rightly. With `PLAYWRIGHT_BROWSERS_PATH` they can lie in another folder, both when they are installed and in the script.
- **What the walls need beyond the browser's:** starting and reading `/bin`, `/usr/bin` and the folders in `tools`, the `sysctl` names `machdep.cpu.*` and
  `sysctl.proc_translated` (without them, Playwright looks for the browser of another kind of Mac), and reading `/private/etc/hosts`. Without that file, `localhost` isn't found, and each test fails that sends a request itself.
- **Downloads need `MAC_CHROMIUM_TMPDIR`,** set to the command's own folder. Without it, Chrome writes a download to the system's temporary folder first, and each download ends as `canceled`. A builder in the trial didn't see one saved because of that. The script for Playwright sets it.
- **Not the system's name service** (`/private/var/run/mDNSResponder`): with it `localhost` is found too, but so is every name on the internet, and a name that is asked for can carry data out.
- **`sysctl-read` has to stay a list of names,** as for the browser, and so does its line `(deny system-mac-syscall …)`. With all of `sysctl` open, a program got the list of all running programs and connections. With the list, both were refused, and the browser tests passed as before.
- **`/bin/sh` didn't start** in these walls, as it reads `/private/var/select/sh`. `/bin/bash` did, with a harmless warning.
- **`/usr/bin/perl` didn't start** in walls like these, as macOS wants to know first whether it is protected. `curl` stopped too, as it couldn't read a file in `/private/etc/ssl`. `nc` works, and tells a wall, "Operation not permitted", from a port where nothing listens.
- **Stopping the script alone left its server running.** Stopping the whole group ended both.
- **A worker can look at a picture only if it lies in its clone.** Claude Code's `Read` refuses the temporary folder. The page for projects should say so.

## Notes

Built on 2026-12-30, on a Mac with macOS 27.2. The owner said that the slice is ready on that day.

- **Criterion 7:** the test with the real walls passed on this Mac. GitHub skips it.
- **Criterion 8:** `bench/walls/run.py --command` ended with 0. Its [page](../../../bench/walls/README.md#a-projects-command-beside-a-worker) has the numbers.
- **Criterion 11 is not met to the letter.** The slice is `done` all the same, after the owner had seen the list below: tests that start their own browser are to be rewritten in time, and a way to single websites waits for a real need, see [the plan](spec.md#not-in-it). The project is a larger web app with 2,246 browser tests. Its tests were not changed. 200 are skipped by the project itself. 2,026 passed behind the walls, some of them only when they ran
  again without other work on the computer. The other 20:
  - 7 start a browser themselves with `chromium.launch()`, which can't work behind the worker's walls.
  - 7 need the project's fonts, which its page loads from the internet.
  - 2 expect a newer Chromium than the one that belongs to the project's Playwright. Playwright's server drops the `executablePath` that names it. They fail with that server without walls too.
  - 3 check the page beside a scrollbar, and failed without hopper too on this computer.
  - 1 failed now and then, and passed 24 times of 24 when repeated. Why isn't known.
- **The time zone:** in that project, a browser behind the walls was in UTC. The walls now let the command read the file that names the zone.
- **The watcher ends the command, not hopper.** Only the watcher knows a process that has left the group and whose parent is gone. hopper closes its input, gives it 3 seconds, and then stops what is left as before. The browser's helper ends in the same way now.
- **`servo check` gives the checks an empty home folder,** and `prove.py` runs it before the part behind the walls. So a check that starts a browser from the home folder fails there. It did before this slice too.
- **`scripts/build_host_packages.py` is an owner file.** It takes from `playwright.sh` the right to be run, so its change comes in a pull request of its own, before this one.
