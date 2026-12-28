---
status: accepted
---

# ADR-0007: a project may have a test environment beside its worker

Accepted by the owner on 2026-12-27. The owner had asked for the wider form: not only a browser, but also what an Android app needs, for example.

## Context

A worker has to see whether its work is right before it hands it over. Some projects need more for that than a test command: a browser, a phone emulator, a database. Not all of it can run behind the walls. If it can't, the worker
builds blind, and learns from the check on GitHub what was wrong, one try later.

There are three places where a project's work can be tried:

| Where | What belongs there | How |
|---|---|---|
| **Inside the walls**, with the worker | compilers, SDKs, unit tests, a server that the tests start | `tools`, `setup` and `local_servers`, as today |
| **Beside the worker**, in walls of its own | what can't start inside, such as a browser | this decision |
| **On GitHub** | everything, as the last word. For what fits in neither of the others, the only place | servo's check, as today |

**Tried on 2026-12-27:** Chrome doesn't start inside, as it has to register a service with macOS. No setting of Claude Code's sandbox helped: not `allowMachLookup`, also not with `"*"`, not `allowAllUnixSockets`, and not
`local_servers`. Beside the worker it works ([slice 008-01](../specs/008-a-browser/slice-01-browser.md)). Java and the Swift compiler start inside.

**Not tried:** the Android SDK, its emulator, and Apple's simulator. None of them is on the computer of the trial.

## Decision

`test_environment` in main's `hopper.json` names what hopper provides beside a worker, by kind. It is off by default. The first and only kind for now is `browser`. What ADR-0004 says about the worker's own walls stays as it is.

**Each kind has to keep these rules:**

1. **hopper decides what runs.** The program comes from `hopper.json` and lies where the worker can't change it. The worker may only ask for what the kind offers, never for a command.
2. **It has walls of its own**, closed unless something is named, and `bench/walls` tries to get out of them.
3. **It ends with the try**, also if hopper is killed.
4. **A helper of its own starts it**, not hopper itself. So whatever a worker sends can't keep hopper from stopping the worker in time.
5. **It is a choice for each project.** Only the owner can turn it on, as no worker may change `hopper.json`, and each try says that it is on.
6. **A new kind needs a trial, a slice of its own and the owner's yes.** hopper refuses a kind that it doesn't know.

**For the kind `browser`:** only Chrome's headless shell, with options from a list. It reaches this computer and no other, reads the system's libraries and fonts, its own program and its own folder, and writes in its own folder only. Of the
system's services it uses only those with Chromium's own name. It needs `local_servers`, as the tests talk to it over a local port.

## What Android would need

Reasoned, not tried. It would be two steps, and the first may be enough for much of the work:

1. **Building and unit tests, inside the walls.** This needs no new kind. Two things are in the way today: `tools` refuses every folder in `~/Library`, where Android Studio puts the SDK, and what Gradle downloads has to be there before the worker starts.
2. **Tests on an emulator, beside the worker.** This would be a kind `android`. The hard part is `adb`, which the tests use to talk to the emulator. It also controls a real phone that is plugged in, so the worker must not reach the owner's own `adb`.

An iPhone app would be a third case. Apps in Apple's simulator run as programs of the owner's computer, so walls for it are harder to make.

**Before a second kind is built, it is compared with a virtual machine for the whole worker.** One kind is less work than a machine. With several, a machine may be simpler and safer than a set of walls for each.

## Options rejected

- **Only a browser, without the wider form.** The next kind would then get a setting and rules of its own.
- **A setting that starts any command beside the worker.** It would fit every project at once. But what the program then does for the worker is open, and nobody could say what the walls still hold.
- **Building Android now as well.** Nothing of it has been tried, and no project waits for it.
- **`excludedCommands` in Claude Code's sandbox.** It frees a whole command, here the test run. The worker writes the tests, so it could run anything outside the walls.
- **Leave it all to GitHub.** It needs no code, and stays the way for a project that doesn't want this. But each look then costs a try.
- **One browser for a whole try.** Tests start and stop browsers themselves and expect a fresh one each time.
- **The full Chrome.** It wants to register with the window system, which would open much more.
- **A container or a virtual machine now.** It stays the next step, as in ADR-0004, and is much more to install for each project. A container on a Mac runs Linux, so it wouldn't help with an iPhone app.

## Consequences

- hopper now starts a program that the worker talks to outside its walls. If that program has a hole, a worker that uses it stands in the program's walls, not in its own. Claude Code's sandbox has more people looking at it than ours.
- `sandbox-exec` works, but Apple calls it deprecated. If it goes, this goes. Claude Code's own sandbox rests on the same part of macOS.
- With a browser on, any program on this computer may talk to it while it runs, as with every browser that Puppeteer starts.
- If another program built on Chromium runs on this computer, the browser may reach its services with Chromium's name. That can't be told apart by the name.
- Somebody who breaks the browser itself could go through the names of all files on this computer, though not read them: Chrome doesn't start without the call that tells them. A worker can do that without a browser, too. A page can't. (Corrected on 2026-12-28: it said that such a browser could only find out which names exist.)
- `bench/walls` has to run again when the browser changes, as after an update of Claude Code.
