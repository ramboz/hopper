---
status: done
tests: acceptance/test_011_02.py
needs: [011-01]
---

# 011-02: The browser goes out of hopper

hopper has two ways to the same thing after 011-01. The older one, `browser`, is for Puppeteer only, and is about an eighth of hopper's code. A project that uses it changes to a script of its own, and then it goes.

## Acceptance Criteria

1. **First the proof.** In the project that uses `browser` today, all its browser tests pass from inside a worker's walls with a script of the project in its place. Its tests don't change. If that fails, `browser` stays, this slice ends here, and the reason is written
   under Notes. **Done on 2026-12-31, see below.**
2. **The script for Puppeteer** is `skills/setup/puppeteer.mjs`, beside the one for Playwright, and comes with each package.
   - **One file with two sides.** hopper runs it as `command`, without options. The tests find the same file where they look for a browser, and Puppeteer runs it with a browser's options. It then asks the first side for a browser, and says what that browser says.
   - It runs with Node alone, without a package. The path of the browser stands in it once, as an example below `/Users/you/`. The variable for the tests is `PUPPETEER_EXECUTABLE_PATH`, until the owner writes another. Its value is a path from the root of the project.
   - As today, each test that starts a browser gets a fresh one, with a folder of its own. It ends with the test, however that ends, and the folder goes.
   - There is no limit of six, and no list of options: the walls around the command hold. The script passes on what a test asks for, and always adds `--no-sandbox`, as hopper's own did: Chrome can't set up its own walls inside these, and ends at once.
   - **Nothing that a test sends or does ends it,** such as a test that is killed, half a request or a wrong one.
   - It listens on this computer only. If the browser is missing or can't be run, it says so and ends, before a worker costs money.
3. **`browser` is refused by name,** by `hopper run` and `hopper status`, with a sentence that says what to do instead, `command`, and where the script is.
4. **It is gone everywhere:** the code, its tests, its part of `bench/walls`, and what the README, `docs/architecture.md` and the skill `setup` say about it. README and skill name the new script, and the headless shell that it needs.
5. **The limit goes down** to the lines that are there, rounded up to the next 50.

## Notes

**Criterion 1, tried on 2026-12-31** in a copy of that project, with the released 0.2.0-beta.5 in its real walls and without a paid worker. 321 of its 322 tests in this trial passed with the script, and neither they nor the app changed. The other one looks for a browser that the project
installs in its own folder, which a clone doesn't have, so it fails with `browser` too. The time is about the same. The project has changed to the script since.

With all test files at once, `browser` failed 78 of these tests: it allows six at a time, and the tests don't say so.

**Two faults in the first version of the script** ended it, and with it all browsers of the try: a test that was killed, and a request that was JSON but no list. The acceptance tests hold both.

**For whoever builds it:**
- `tests/test_browser.py` has a few things that stay: helpers that `tests/test_beside.py` takes from it, and the tests of `bench/walls/browser_probe.py`, which `--command` needs.
- `python3 bench/walls/run.py --command PATH` has to end with 0 on a Mac, as the bench changes.
- The owner took the tests of [008-01](../008-a-browser/slice-01-browser.md) away with this plan, as they hold what goes here. `tests/test_browser.py` covers the old browser until then.

**Built on 2026-12-31,** in a session on a Mac.
- **`--no-sandbox` is always added by the script.** Without it Chrome ends at once, as it can't set up its own walls inside these. The project of criterion 1 didn't show that, as its tests set the option themselves. The acceptance test forbade the option, and the
  owner corrected it. hopper's own test holds it too. Tried in the real walls with a real browser: a page opened with and without the option in the test's own list.
- **`"browser": null` is refused too.** It meant "no browser" before.
- **The bench lost seven attempts:** three options that hopper's helper refused, and four that a command may do. Its result of this day is in its [README](../../../bench/walls/README.md).
- **A script that is killed hard leaves its browsers behind,** if it runs without hopper. With hopper, the watcher ends them.
- `hopper/` has 1,642 lines, so the limit is 1,650.
