---
status: accepted
---

# ADR-0012: No mocks in tests

## Context

tally is a small command-line expense log written in Python. All of its state lives in a single file, with one JSON object per line. Three commands, add, list, and report, read or append to that file and print results. The project began as a weekend tool for one person, and its first test suite was written quickly, mostly to cover argument parsing. The file format had never been written down anywhere except in the code.

The trouble came during a refactor of the reading code. The author changed how lines were split and decoded, and the tests stayed green. They had been written against a patched open call and a stubbed reader, so they checked only that the code asked for the right things. Nothing checked that a line written by add could be read back by list, or that report summed what was actually on disk. The bug surfaced only when the tool was run by hand against an existing file.

That experience made the testing approach a live question. Replacing the file layer with doubles is the usual reflex in Python, and it does keep tests fast and isolated. Mocking is also familiar to most Python developers and needs almost no setup. But for a tool whose whole contract is the bytes it leaves behind, a double tests the author's assumptions about those bytes rather than the bytes themselves.

Real files are cheap here. Each test can create a temporary directory, run the commands the way a user would, and inspect the resulting file. The whole suite still runs in well under a second, so the speed argument that usually favours doubles carries less weight. Writing the tests this way also forces the question of what the file should look like to be answered explicitly, rather than hidden inside a mock's expectations.

## Decision

Tests use real files. Nothing of tally is replaced by a stand-in.

## Options rejected

Three alternatives were weighed during the refactor, and each was turned down for reasons specific to tally.

**Patching `open` with `unittest.mock`.** This keeps the test run away from the disk entirely, and the setup is short. The assertions, however, end up describing calls rather than contents. A test can confirm that a string was passed to a write method, but not that the string parses back into an entry that list will print. Every change to how lines are written then breaks tests that should only care about the outcome.

**An in-memory fake store.** A small class that holds the lines in a Python list and mimics reading and appending is more honest than patching, because it at least behaves like a file. Yet the code under test still differs from the code users run. Line endings, encoding, and append semantics are exactly the details a fake quietly simplifies, and those are the details most likely to break.

**Calling command handlers directly.** Skipping the argument parser and passing prepared values straight to internal functions avoids both the disk and the command line. The cost is that the parser and entry point go untested. Users never call those handlers; they run the program with arguments, so a test that bypasses that path covers a route nobody takes.

## Consequences

Tests run against real files, so they exercise the same reading, writing, and parsing code that a user runs. A failure in list after a change to add now shows up in the test suite rather than in a manual run. A passing test also means something concrete: the command produced the file it claims to have produced.

The cost is some setup. Each test creates its own temporary directory and writes whatever starting content it needs, and the helpers have to clean up afterward. Tests are somewhat slower than they would be with doubles, though on a file this small the difference is a few milliseconds per test.

Some failures will depend on the environment, such as file permissions or line-ending behaviour on different operating systems. Those are harder to diagnose than pure-logic failures, but the file that caused them is available to inspect, which usually makes the cause plain. Changes to the on-disk format will also require updating fixtures written as real files. That is intended, since the format is the contract and the tests should show when it changes.
