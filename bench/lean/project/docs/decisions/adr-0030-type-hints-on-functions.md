---
status: accepted
---

# ADR-0030: Type hints on functions

## Context

`tally` is a small command-line expense log. Each expense is stored as one JSON object per line in a single file, and three subcommands operate on that file: `add` appends a record, `list` prints records, and `report` totals them by category. The package is split into a few modules: a command-line entry point, a storage module that reads and writes the file, and a reporting module that computes totals. The entry point and the reporting module both call functions in the storage module, so the signatures of those functions form the interface between parts of the codebase that change at different times.

Until now, none of those functions have carried annotations. A caller has had to read the docstring or the implementation to learn whether a function returns a list or a generator, whether an amount is a string or a number, and what a missing value looks like. Recently this caused a real defect. The reporting module began receiving records from a loader that returns dictionaries with optional keys, and the first version of its call passed an amount as a string where a number was expected. The mistake was caught only after a report printed a wrong total, which is a poor way to discover an interface mismatch.

The project has no type checker configured, and CI runs only the unit test suite. Contributors use a mix of editors, and most of them show parameter and return types only when the source states them. Annotated signatures give every editor and reader the same information without requiring anyone to run extra tooling.

This record covers only the functions that other modules call. Helpers used within a single module are outside its scope, and it does not decide how the annotations are checked.

## Decision

Functions that other modules call have type hints. No type checker runs in CI.

## Options rejected

**Run a type checker in CI.** A checker such as mypy or pyright would catch the mismatch described above before merge, and it would do so on every change without anyone remembering to look. The price is a development dependency, a CI step, a configuration file to maintain, and a backlog of errors to resolve the first time it runs against existing code. For a project of this size, those costs outweigh what the checker adds over readable signatures, so this option was not adopted.

**Document types in docstrings only.** Most public functions already have docstrings, and writing the types there would keep the information in one place that readers already consult. The drawback is that docstrings are free text that no tool parses. They drift from the code when a signature changes, and editors do not use them to flag a call that passes the wrong kind of value. The defect above happened in a docstring-only codebase, so this option would have left the original problem in place.

## Consequences

Functions that other modules call now carry parameter and return annotations, so a reader can see the shape of a value at the point of use. Editors that read annotations will show them in completion and hover text, and they can highlight an obvious mismatch while the code is being written.

Nothing in the pipeline enforces these annotations. A wrong annotation will stay wrong until someone notices it, and a call that passes the wrong type will still fail only at runtime, as it did before. The tests remain the only automated check, so behaviour that no test exercises is still unverified by machine.

Contributors who change a signature must also update its annotations in the same change. That is a small extra step, and reviewers will need to check it by reading the diff. Modules that do not yet have annotations will look inconsistent until they are converted, and this record does not set a schedule for that conversion.
