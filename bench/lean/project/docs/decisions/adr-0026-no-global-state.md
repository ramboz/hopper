---
status: accepted
---

# ADR-0026: No global state

## Context

Tally is a small command-line expense log. Each entry is written as one JSON object per line in a single data file, and three commands operate on that file: add appends an entry, list prints entries, and report summarizes totals by category. The program is small enough that one developer can hold its whole structure in mind, which makes early shortcuts tempting.

The command modules read the data file at import time into a module-level list, and the add command appended to that list while also writing to disk. The report module kept its own running totals in a second module-level dictionary, filled in as a side effect of importing. Nothing looked wrong when the tool ran from the shell, because each invocation was a fresh process and its state disappeared when it exited.

The trouble appeared in the test suite. Tests run many scenarios inside one interpreter, so state left behind by one test leaked into the next. A test that added an entry changed what a later listing test saw, and failures depended on test order. Fixing this meant writing reset helpers that reached into private module variables, and every new test had to remember to call them. The helpers grew each time a module gained another cached value.

The underlying problem is that the answer to what the log currently contains depended on when a module was imported and on what had already run in the same process, not on the arguments passed in and the file on disk. A reader of any function had to search the package to learn what it could see and change, and tests could not easily construct a clean starting point. The team needed a way to stop this pattern from returning as the tool grows.

## Decision

Modules keep no changeable variables at the top level.

## Options rejected

The first alternative was a single shared state module, holding the loaded entries and the file path, that every command imports and updates. This moves the variables into one place, which looks tidier, but the state is still global. Any module can change it, and tests still have to reset one object between cases. A reader of a command still cannot tell from its signature which entries it depends on, and a new contributor would reasonably copy the pattern because it works in the shell. Relocating the problem does not remove it.

The second alternative was a singleton class created at import, with the same state held as instance attributes and reached through a module-level getter. The wrapper hides the global behind a function call, but every call returns the same instance, so the lifetime, the hidden dependency, and the ordering effects all remain. Subclassing it for tests would only be a partial fix, since the instance is still found through the same hidden lookup. It adds a layer of ceremony without changing how the code behaves.

## Consequences

Commands and reports will receive what they need as explicit arguments: the file path, the loaded entries, or a store object that the entry point creates and passes down. Each function can be tested by calling it with different inputs, and the reset helpers can be deleted. Signatures become longer, and the entry point carries more wiring than before. A developer who wants a value deep in the call chain must thread it through each layer, which costs some typing and is more visible in review. Each invocation reads the data file when a command runs, so output reflects the disk at that moment rather than a cache from an earlier import. Reviewers can spot departures by scanning for module-level assignments of mutable values, and tests gain a clean starting point by construction. The cost is accepted because the tool is small enough that threading a few arguments stays manageable.
