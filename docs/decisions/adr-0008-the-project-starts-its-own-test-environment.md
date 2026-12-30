---
status: accepted
---

# ADR-0008: the project starts its own test environment, and hopper shuts it in

Accepted by the owner on 2026-12-30, who had said that hopper should be more flexible here and leave this to a command of the project. It replaces [ADR-0007](adr-0007-a-test-environment-beside-the-worker.md), which holds for the browser that hopper brings until that goes.
What ADR-0004 says about the worker's own walls stays as it is.

## Context

Some tests need something that can't start behind a worker's walls, such as a browser. ADR-0007 lets hopper provide it beside the worker, one kind at a time, and each kind needs code in hopper. The only kind so far is a browser, for tests
that start it the way Puppeteer does.

**What has changed since:** the second project with a screen uses Playwright. It talks to its browser over a pipe and with options of its own, and hopper refuses both. So a worker there can't run a single browser test. The next project
may need an Android emulator, a database or a real website. hopper can't know them all.

ADR-0007 rejected "a setting that starts any command beside the worker", because "nobody could say what the walls still hold". That was reasoned and not tried. **Tried on 2026-12-30,** on macOS 27.2:

| What | Result |
|---|---|
| A short script in the project starts Playwright's own browser server, in walls that are closed unless something is named | it starts, and pages are drawn |
| 34 browser tests of a real project use it, unchanged. One variable tells them where it is | 33 pass, and one skips itself |
| A page opens the internet, by name and by number, and a file in the owner's home | refused |
| A program in the same walls lists the home folder, `/Applications` and `/private/tmp`, reads the owner's git settings, opens an app, steers the Finder, uses the clipboard, asks for the keychains, opens the internet, or writes outside its folder | refused, each one |
| A program in the same walls asks the system for all running programs and open connections | refused, after a check had found that the first version of the walls let it through |
| The script is stopped alone | its server goes on. It ends if the whole group is stopped |

So for a command that stays shut in, one can say what the walls hold: the same as for any other, because hopper makes them and not the command.

## Decision

`test_environment` in main's `hopper.json` names **a command of the project**. hopper starts it beside the worker, for one try. The command starts what the tests need, and says where it is. hopper no longer knows what that is.

1. **The owner decides what runs.** The command comes from main's `hopper.json`, and runs in a copy of main that the worker can't change. What a worker writes in the script counts only after it is merged. With `"merge": "auto"` nobody
   may have looked at that, so the script and all that it runs or loads belong in `owner_files`.
2. **hopper makes the walls, not the command.** They are closed unless something is named: this computer and no other, no file in the home but the folders in `tools`, and one folder to write in.
3. **It ends with the try,** with all that it started, also if hopper is killed. Whatever the worker or the command sends can't keep hopper from ending the try in time.
4. **hopper hands on only the names that main's `hopper.json` lists,** with the values that the command prints. They reach Claude Code itself, which runs outside the walls. So a name that steers Claude Code, a shell or a proxy is refused. The command gets nothing of the owner's
   environment, where a login may lie.
5. **It is a choice for each project,** off by default, and each try says that it is on.
6. **What can't be shut in needs a word of its own,** `"walls": false` beside the command. It isn't built now. It comes with the first project that needs it, after a trial there and with the owner's yes. Then each pull request says that it was
   open, and such a project may not have `"merge": "auto"`.

**The kind `browser` goes** once the project that uses it has a script for Puppeteer which does the same. Until then, what 0007 says about that kind holds. If the script can't do it, the kind stays.

## What this gives up

- **hopper can't say what the command does for a worker.** For the browser, it takes only options from a list. A command may do whatever the worker asks, inside the walls. So a script that offers the worker too much stands in the walls that hopper made, and no
  longer behind a list as well.
- **The walls are a little wider than the browser's.** A command may run the system's own small programs and what lies in `tools`, and reads `/etc/hosts`, as `localhost` has no meaning without it.
- **Any command can open a port that the local network reaches,** if its script asks for that. macOS doesn't tell the two apart in these walls. Tried: a program that listened on all addresses could be reached at this computer's address in the local network. And any program on this computer can use what
  the command starts. The scripts from `setup` listen on this computer only.
- **A program that cuts all ties on purpose may stay after the try,** inside the walls. Tried with hopper's code of today. It is the same for a broken browser.
- **A broken program can go through the names of files,** though not read them, as with the browser.

## What it means for each kind of test

| Tests with | How it goes |
|---|---|
| Playwright | shut in, tried |
| Puppeteer | shut in, with a script that stands where the tests look for a browser. Works in hopper today, but not tried as a script of the project |
| A database, or another server | shut in, not tried. It has to lie in one of the folders in `tools`, so not one from Homebrew |
| Real websites | only with open walls. macOS can open a wall for all addresses or for this computer, not for single sites. A worker could then send the project's code anywhere. Such tests are better left to GitHub |
| An Android emulator | only with open walls, not tried. Its control program `adb` also steers a real phone that is plugged in |
| Apple's simulator | only with open walls, not tried. Its apps run as programs of this computer |

For the last two, a virtual machine for the whole worker is compared first, as ADR-0007 says already.

## Options rejected

- **A second kind, `playwright`, in hopper.** It would solve this one case with some hundred lines, and the next tool would need its own again.
- **The command without walls, for all.** It is the simplest, and fits every project at once. But a worker that steers a browser could then send out the code, and read each file that the owner can read.
- **The command from the worker's own copy.** The worker could then change what runs outside its walls.
- **A proxy that opens single websites.** It would answer the case of real websites. No project needs it yet, and it is much more to build and to get wrong.
- **Leave it all to GitHub.** It stays the way for a project without a command. But then the builder never sees its own work, and each look costs a try.
- **A virtual machine now.** As in ADR-0004 and ADR-0007.

## Consequences

- A new tool needs a script in the project, and no new version of hopper.
- A project has to write that script. The skill `setup` brings one for Playwright and one for Puppeteer.
- hopper gets smaller when the browser goes.
- `bench/walls` tries the walls of the command as it does those of the browser.
- `sandbox-exec` works, but Apple calls it deprecated, as ADR-0007 says.
