---
status: accepted
---

# ADR-0059: Tests run the real command line

## Context

The tally project is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a single file, and the program offers three commands: `add` records a new expense, `list` prints the stored entries, and `report` totals them. The code is short, but the behaviour users depend on lives in how the pieces fit together at the command line: argument parsing, reading the file, writing to it, and printing output. A bug in any of those layers would be invisible to a test that only imports functions from the package. The project has few moving parts, so the cost of a full run is small, and that makes running the real program practical.

Early tests called the internal functions directly. They were quick and easy to write, but they bypassed the entry point that people actually run. When the argument parser was refactored, the suite stayed green while `python3 -m tally report` printed the wrong totals, because nothing exercised the module entry point at all. The gap was found by hand, during a demonstration, and not by any failing test.

Tests also need somewhere to write. Pointing them at the developer's real log would make results depend on personal data and would let one test damage the state another test relies on. Each test therefore gets its own temporary folder with a fresh log, which is removed when the test finishes, so no test depends on the machine it runs on or on the order in which tests run.

## Decision

Tests start `python3 -m tally` in a subprocess against a log in a temporary folder.

## Options rejected

**Calling the command functions directly.** The tests could import the command handlers, pass them an argument list, and capture what they print. This is quick and makes assertions easy to write. It still skips argument parsing and the `__main__` module, which is exactly where the earlier regression lived, so it repeats the gap we already had. Rejected.

**Replacing the file and terminal with in-memory fakes.** The tests could swap file access and standard output for fakes, keeping every run inside one process and removing the need for temporary folders. This is fast and fully isolated. However, the fakes encode our assumptions about how the file is opened, read, and written, so they agree with the code by construction. They cannot catch problems such as a missing parent folder, a file left unflushed, or output that ends differently on a real terminal. Rejected.

**A shared fixture log kept in the repository.** The tests could all read and append to one sample file committed alongside the code. This is simple to inspect, but the tests would then depend on each other's writes and on the order they run in, and a failing run would leave the repository dirty. A reviewer would also have to read the file to know what a test expects, which makes the assertions harder to follow. Rejected.

## Consequences

Every test now starts a fresh Python interpreter, so the suite runs more slowly than in-process tests would. At the current size of the project that cost is small. Assertions check what a user actually sees: the exit status, the standard output, and the file left behind. When a test fails, the failure describes a user-visible symptom, and breakage in the entry point or argument parsing is caught immediately rather than found by hand. Each test works in its own temporary folder, so the tests can run in any order and in parallel without coordinating. Maintainers reading a failing test see a command they could type themselves, which makes reproducing a problem a matter of copying the line into a shell. Output checks remain exact, so changes to wording will show up in the suite and need a deliberate update. Because the tests invoke `python3` by name, they run only on machines where that name refers to a Python 3 interpreter.
