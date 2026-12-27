---
status: proposed
---

# ADR-0007: a project may have a browser started beside its worker

Proposed on 2026-12-27. Only the owner accepts it, as it makes a new opening in the walls.

## Context

A project whose tests drive Chrome doesn't fit hopper. On macOS, Chrome has to register a service of its own with the system, and Claude Code's sandbox refuses that. No setting of it helped: not `allowMachLookup`,
also not with `"*"`, not `allowAllUnixSockets`, and not `local_servers`. As one single process Chrome does start, but then it can't open a page for Puppeteer, also not outside the walls.

So a worker would build blind, and see what the browser says only from the check on GitHub, one try later.

A trial on 2026-12-27 started Chrome outside the worker's walls, in walls of its own, for a TypeScript project with Puppeteer. The project's own browser tests ran from inside a worker's walls against it. The numbers
are in [slice 008-01](../specs/008-a-browser/slice-01-browser.md). It cost nothing, as a stand-in answered in place of the model.

## Decision

With `browser` in main's `hopper.json`, hopper starts that one browser when a command of the worker asks for it, and stops it when the command lets go of it, at the latest when the try ends. It is off by default. What
ADR-0004 says about the worker's own walls stays as it is.

- **hopper decides what runs.** The program comes from `hopper.json` and lies where the worker can't change it. Of the options that the worker names, hopper takes only those on a list of its own, and refuses the rest.
- **The browser has walls of its own**, made with macOS's `sandbox-exec`, and closed unless something is named. It reaches this computer and no other. It reads the system's libraries and fonts, its own program and
  its own folder. It writes in its own folder only. Of the system's services it uses only those with Chromium's own name.
- **A helper of its own starts it**, not hopper itself. So whatever a worker sends can't keep hopper from stopping the worker in time.
- **Only Chrome's headless shell.** The full Chrome wants to register with the window system, which would open much more.
- **It needs `local_servers`**, as the tests talk to the browser over a local port.
- Only the owner can turn it on, as no worker may change `hopper.json`. Each try says that it is on.

## Options rejected

- **Leave browser tests to GitHub.** It needs no code, and stays the way for a project that doesn't want this. But each look at a browser then costs a try.
- **`excludedCommands` in Claude Code's sandbox.** It frees a whole command, here the test run. The worker writes the tests, so it could run anything outside the walls.
- **Start the browser once for a whole try.** Tests start and stop browsers themselves and expect a fresh one each time.
- **Take all options that the tests name.** Some start other programs or open the browser to the network.
- **Another browser or driver.** Playwright starts a browser on the same computer too. Its Firefox and WebKit weren't tried.
- **A container for the worker.** It would solve this too, and stays the next step, as in ADR-0004. It is much more to install for each project.

## Consequences

- hopper now starts a program that the worker talks to outside its walls. If Chrome has a hole, a worker that uses it stands in the browser's walls, not in its own. Those are at least as tight for files and the
  internet, but Claude Code's sandbox has more people looking at it than ours.
- `sandbox-exec` works, but Apple calls it deprecated. If it goes, this goes. Claude Code's own sandbox rests on the same part of macOS.
- With it on, any program on this computer may talk to such a browser while it runs, as with every browser that Puppeteer starts.
- If another program built on Chromium runs on this computer, the browser may reach its services with Chromium's name. That can't be told apart by the name.
- Somebody who breaks the browser itself could find out which names exist in the owner's folders, though not read them. A page can't.
- `bench/walls` has to try the browser's walls as well, and to run again when the browser changes.
