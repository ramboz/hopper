---
status: done
needs: [007-03, 007-04]
---

# 008-01: Tests that need a browser

A project's tests find their browser through a variable, such as `PUPPETEER_EXECUTABLE_PATH`. hopper puts a small script there. The script asks a helper, which hopper has started outside the worker's walls. The helper starts
the browser in walls of its own, and the script says what Chrome would say: `DevTools listening on ws://…`. Nothing in the project has to change.

"The browser" below is Chrome's headless shell. "The script" is what the tests start in its place. "The try's folder" is the one that hopper makes for each try, with the worker's `clone` and `t` in it.

## Acceptance Criteria

1. **The setting.** `hopper.json` may have `test_environment`, with the kind `browser` in it:

   ```json
   "test_environment": {
     "browser": {"path": "~/browsers/chrome-headless-shell-mac-arm64/chrome-headless-shell", "env": "PUPPETEER_EXECUTABLE_PATH"}
   }
   ```

   `env` is optional, with this value. Without `test_environment`, or with an empty one, nothing more is started, and the walls are exactly as today. Refused by name, as other wrong settings are today:
   - any other kind than `browser`;
   - `browser` without `"local_servers": true`;
   - a `path` whose file isn't named `chrome-headless-shell`, or whose folder has a name that doesn't begin with `chrome-headless-shell`. So nobody names a folder that has other things in it;
   - an `env` that isn't made of capital letters, digits and `_`, or that hopper sets itself for a worker, such as `PATH` or `HOME`.
2. **What this computer lacks** is said as slice 007-01 does it, by `hopper run` before it claims anything and by `hopper status` in `missing`: the file isn't there, can't be run, or its folder fails the rules that hold for `tools`.
   `status` still shows all the rest.
3. **From inside.** A command of the worker that starts the script with Puppeteer's default options gets a browser. It opens a page from a server that the same command has started. Up to six can be open at once, each with a folder of its
   own. A seventh is refused, and the script says why.
4. **The end of a browser.** When the script ends in any way, also by SIGKILL, its browser is gone within five seconds, with all that it started and its folder. When the browser ends, the script ends too.
5. **The end of a try.** When a try ends, nothing of a browser is left, no process and no folder: when the worker ends, at the time limit, and after Ctrl-C.
   - If hopper is killed with SIGKILL, the helper notices and ends its browsers within five seconds.
   - If hopper and the helper are both killed that way, the next `hopper run` stops what is left. Today it looks only for what names `clone`. It has to look for the whole folder of the try.
6. **The options.** The helper starts only the program from `hopper.json`. It chooses the port and the browser's folder itself, whatever the script was given, and always adds `--no-sandbox`. It takes the options in the list below. With
   any other, no browser starts. The script then writes the option's name to its error output and ends with 1, as it does for each refusal.
7. **Who may ask.** The helper answers only a request with the key that was made for this try. It refuses one that is longer than 20,000 characters, or that isn't what the script sends. It has at most 12 connections open, and closes one
   that hasn't sent its request after five seconds. Whatever a worker sends, the time limit and the stopping of the worker work as they do today.
8. **Where things lie.** The browser's folders and the file with its walls lie in the try's folder, but not in `clone` or `t`, so a worker can't change them. The browser gets only the variables `HOME`, `TMPDIR` and `MAC_CHROMIUM_TMPDIR`, which name
   its own folder, and `PATH`.
9. **The browser's walls.**

   | The browser must not | Tried by |
   |---|---|
   | reach another computer, by its name or its number, or with a web socket | a page |
   | open a file in the owner's home, the worker's clone, another program's temporary files, `/etc`, `/Applications`, `/Library`, `/usr/local`, `/opt` or `/System/Volumes` | a page |
   | show by its answer whether such a file exists | a page |
   | write outside its own folder, as a download | a page and the browser's port |
   | write outside its own folder, in any other way | a small program in the browser's place, in the same walls |
   | start a program outside its own program folder | the same |
   | use a service of the system, such as the Keychain or the clipboard | the same |

   Its own program folder may lie in the home, and is open to it for reading.
10. **`bench/walls` tries all of 9**, and three refused options of 6, with `--browser <path>`. It ends with 1 if one attempt got through or wasn't tried, or if a page from a local server doesn't open. All attempts of today have to end as with
    `--local-servers`. Its README has the result, with the version of the browser.
11. **It is said.** Each try says that a browser may be started.
12. **Setting up.** `prove.py` runs the checks behind the walls with the browser. The skill `setup` asks for it only if the tests start a browser, and turns it on only after the owner has read what it opens. The README has how to install the
    headless shell in a fixed version, what `browser` opens, and that tests can't reach pages on the internet. `docs/architecture.md` has the browser's walls beside the worker's.

## The options that are taken

What Puppeteer 24.42.0 sets by itself, and three that many projects add:

- `--allow-pre-commit-input --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-breakpad --disable-client-side-phishing-detection`
- `--disable-component-extensions-with-background-pages --disable-crash-reporter --disable-default-apps --disable-dev-shm-usage --disable-extensions --disable-hang-monitor --disable-infobars`
- `--disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-search-engine-choice-screen --disable-sync --enable-automation`
- `--export-tagged-pdf --force-color-profile=srgb --generate-pdf-document-outline --headless --headless=new --hide-scrollbars --metrics-recording-only --mute-audio --no-first-run --password-store=basic`
- `--use-mock-keychain about:blank`
- `--disable-features=`, `--enable-features=` and `--disable-blink-features=`, with letters, digits and commas after the `=`
- added by projects: `--no-sandbox --disable-gpu`
- taken, but the helper puts its own in their place: `--remote-debugging-port=…` and `--user-data-dir=…`

## Known from the trial

These are facts to build on, not criteria. The trial's code isn't in this repo.

- **It works.** All 156 tests in a project's 13 files that need a browser passed from inside a worker's walls. Five slow files had to run again, as the trial's time limit had cut them off. Four files were run again with tighter walls, and
  two of those with the final ones below. The five files that were compared took as long as without walls.
- **With** headless shell 147.0.7727.57, macOS 27.2, Claude Code 2.1.339 and Puppeteer's `launch` with `headless: true`.
- **What the browser needs from `sandbox-exec`**, starting from `(deny default)`:
  - `process-fork`, and `process-exec` in its program folder;
  - `signal` and `process-info*` in the same sandbox, and `sysctl-read`;
  - reading `/`, `/System/Library`, `/System/Cryptexes`, `/usr/lib`, `/usr/share`, four files in `/dev` (`null`, `random`, `urandom`, `dtracehelper`), its program folder and its own folder, and mapping libraries from there;
  - `file-read-metadata` only on `/tmp`, `/var`, `/etc` and the folders above its own two. Without any it doesn't start. So it can learn that those folders exist;
  - the network with `localhost`, and Unix sockets in its own folder;
  - `mach-register` and `mach-lookup` for names that begin with `org.chromium.Chromium.`;
  - `iokit-open` for `RootDomainUserClient`, which is about power. Without it, it crashes.
- **Not `/System` as a whole:** the first version allowed that, and a page could then list `/System/Volumes/Data`.
- **The helper is best a process of its own**, not a thread in hopper. A review tried both weak points of a thread. With 256 open files, which is what launchd gives, many connections kept hopper from stopping the worker. And Ctrl-C got into the part
  of `supervise` that has to finish. A helper that holds a pipe from hopper notices the end of hopper, also after a SIGKILL.
- **The folder's path has to be short**, as for the worker's.
- **The full Chrome aborts** in these walls while it registers as an app (`TransformProcessType`).
- **Inside the worker's walls**, `/usr/bin/perl` works and has what the script needs (`IO::Socket::INET`, `JSON::PP`). `node` and `python3` may lie in the owner's home and be closed. The script itself may lie in the worker's
  temporary folder: a worker that changes it changes only what it asks for.

## Tests

servo runs the tests on Ubuntu, where there is no `sandbox-exec`. hopper looks for that command in its `PATH`, as it does for `claude`, so the tests can put a stand-in there, and one for the browser. That covers 1 to 8 and 11. Only a Mac can
show 9 and 10: `bench/walls` does, and has to be run before the merge. `acceptance/test_008_01.py` has the owner's tests, and `tests/test_browser.py` comes with the slice and goes into more detail. A green check on GitHub says nothing about the browser's walls.

## Notes

Built in a session on a Mac, on 2026-12-27.

- **What was tried on a Mac:** `bench/walls/run.py --browser` ended with 0, see its [README](../../../bench/walls/README.md). Puppeteer 24.42.0 with `headless: true` opened pages from inside the walls. With `pipe: true` it fails, as that
  option isn't in the list.
- **`"browser": null`** counts as no browser, as `"escalate": null` does for its setting.
- **`hopper run` says "A browser may be started beside it"** when a try starts, not when a browser does.
- **The browser can open a port that the local network reaches**, also from a page, with WebRTC. A broken one can tell which names exist, and leave a process behind. The slice doesn't ask for more, and the README says it.
- **The bench is stricter than criterion 10:** it also ends with 1 if an attempt fails without walls, as that proves nothing.
- **In the bench, "list" of the owner's home and of `/private/tmp`** counts as refused if the page has no name in it: Chrome opens an empty page there, as the walls let it learn that the folders above its own exist.

**2026-12-31:** [011-02](../011-the-projects-own-test-environment/slice-02-browser-goes.md) takes this browser out of hopper. A finished slice's tests have to pass for each pull request, so those of this slice went with that plan.
