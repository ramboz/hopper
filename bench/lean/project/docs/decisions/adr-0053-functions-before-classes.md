---
status: accepted
---

# ADR-0053: Functions before classes

## Context

The `tally` tool is a small command-line expense log written in Python. It stores one JSON object per line in a single file and offers three commands: add, list, and report. Each invocation reads the file from top to bottom, does its work, and exits. Nothing runs in the background, and no process keeps information in memory between runs. The whole program is a few hundred lines, and much of that code is argument parsing and output formatting.

When the project was started, the first design question was how to structure the code. Python makes object-oriented design easy to reach for. A developer familiar with that style might introduce an Expense class, a Ledger class holding the file path and cached entries, and a Report class wrapping the aggregation logic. Such a layout looks tidy on a whiteboard, but it adds ceremony the program does not yet need. The data is a sequence of records read from disk. Each record is a dictionary decoded from one line, and the operations on it are simple transformations: append a line, filter lines, sum amounts by category.

The three commands also share no mutable state. Add writes a line, list prints lines, and report computes totals from lines. The only shared structure is the file itself, which is already the source of truth. Wrapping it in an object would create a second copy of that state, one that could drift from what is on disk and would need its own synchronization logic.

The team expects the tool to grow, so the code must accommodate change without anticipating changes that have not arrived. Simple functions over simple data are easy to read and test in isolation, which matters more at this size than future-proofing.

## Decision

Plain functions and dictionaries are used until state really has to be kept together.

## Options rejected

The first option was a class per concept. Expense, Ledger, and Report would each own their behavior, and commands would call methods on instances. This matches how many Python codebases are organized and is easy to explain to newcomers. It was rejected because no concept here has behavior that depends on hidden state. An Expense is a record with no methods worth naming, and a Ledger would only wrap a file path. Each class added a constructor, attribute names, and an extra layer that every change had to pass through, and none of it bought safety or clarity that a function signature did not already provide.

The second option replaced the JSON-lines file with SQLite, using a Database object that owned a connection and exposed query methods. This would give indexed queries and transactions. It was rejected because the file is meant to be readable, editable, and diffable by hand, and the expected data volume is small, so a linear scan handles it comfortably on any ordinary machine. Adding a database dependency also complicates installation for a tool meant to run anywhere Python does. A connection object introduces lifecycle questions such as when to open, commit, and close, none of which the three commands currently need answered.

## Consequences

Most new code will take the form of functions that accept plain values and return plain values. Tests can call these functions with literal dictionaries and check the results directly, without building setup objects. Each function's inputs appear in its signature, so a reader does not have to trace hidden state through methods to see what a piece of code depends on.

The cost is that some functions will accept several dictionaries or long argument lists, and that can become awkward to read. Repeated groups of values passed together are a sign the design is straining, and that may mean shared state has appeared. Until a real case of that kind arrives, the simpler form remains in place.

Because the preference is explicit, introducing a class is a deliberate change rather than a habit. Reviewers can ask what state the class holds and whether that state is truly shared. Developers coming from object-oriented backgrounds may find the style unfamiliar at first, and the reasoning in this record is the place to explain it.
