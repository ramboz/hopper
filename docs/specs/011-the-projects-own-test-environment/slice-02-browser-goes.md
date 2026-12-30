---
status: draft
needs: [011-01]
---

# 011-02: The browser goes out of hopper

hopper has two ways to the same thing after 011-01. The older one, `browser`, is for Puppeteer only, and is about an eighth of hopper's code. A project that uses it changes to a script of its own, and then it goes.

## Acceptance Criteria

1. **First the proof.** In the project that uses `browser` today, all its browser tests pass from inside a worker's walls with a script of the project in its place. Its tests don't change. If that fails, `browser` stays, this slice ends here, and the reason is written
   under Notes.
2. **The script for Puppeteer** comes with the skill `setup`, beside the one for Playwright. As today, each test that starts a browser gets a fresh one, and it ends with the test.
3. **`browser` is refused by name,** with a sentence that says what to do instead, and where the script is.
4. **It is gone everywhere:** the code, its tests, its part of `bench/walls`, and what the README, `docs/architecture.md` and the skill `setup` say about it.
5. **The limit goes down** to the lines that are there, rounded up to the next 50.

## Open

How the script for Puppeteer looks isn't tried. The tests look for a program and not for an address. So a small stand-in has to lie in the project, which asks the command for a browser, as hopper's own does today.
