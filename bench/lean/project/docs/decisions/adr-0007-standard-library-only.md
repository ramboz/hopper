---
status: accepted
---

# ADR-0007: Standard library only

## Context

tally is a small command-line expense log written in Python. It stores entries in a single file, one JSON object per line, and provides three commands: add, list, and report. The program is simple enough that the question of dependencies comes down to one choice: whether to rely only on what Python ships with, or to bring in outside packages.

The deciding fact is where tally runs. It is copied onto machines where nothing can be installed. Those machines may have no package manager, no network access, and no permission to change the Python environment, and the people using them cannot be counted on to prepare them beforehand. In that setting, copying the program's files is the only deployment step that reliably works. Any third-party package would turn that copy into an installation problem, and every such problem would have to be solved separately on each machine. Even a small package adds its own installation steps, version requirements, and failure modes that the operator cannot easily diagnose.

Python's standard library covers what tally needs: reading arguments, reading and writing JSON, file access, date handling, and formatting output. Relying only on it means the interpreter already present on a machine is the entire runtime, so behaviour stays predictable wherever the program lands. Nothing else has to be fetched, pinned, or kept in step with the interpreter.

Testing is the one place where an outside package is used. pytest runs the test suite on development machines. The program never imports it, so it does not travel with the copied files.

## Decision

No runtime dependency outside Python's standard library. pytest is for tests only.

## Options rejected

A command-line framework such as Click or Typer was the most tempting alternative. It would provide generated help text, subcommand handling, and less argument-parsing code. It was rejected because it must be installed on every target machine before tally can start, and those machines cannot accommodate any installation at all. The convenience gained in writing the program does not outweigh that cost. Its benefits are real but secondary here.

Vendoring, meaning copying a third-party library's source into the repository, avoids installation because the code travels with tally. It was rejected anyway. The copied code would have to be updated by hand, its licence notices would have to be carried along, and the project would still depend on code it did not write, with no package manager to report versions or known problems. Copying code in this way also makes its origin harder to see.

Bundling tally and its outside packages into a single zipapp also avoids a separate installation step. It was rejected because building the archive needs tooling on the development side, and it pulls in whole packages to use a few functions, so the file grows and carries code that is never called. The standard library already provides what is needed, with nothing added to the archive.

## Consequences

Development uses the standard library directly, so tally has no dependency list to maintain and no versions to pin for the program itself. Copying tally to a new machine means copying its files and nothing else. A machine's existing Python installation is the only runtime requirement, and nothing needs to be re-verified when a package releases a new version.

Some work costs more as a result. Argument parsing, help text, and error output are written by hand against the standard library's facilities, and they will look plainer than a framework would produce. Contributors who expect a convenience from a third-party package will need to write that code themselves.

pytest is the single exception, and it is limited to development. The test suite needs it on the machine that runs the tests, but the program never imports it, so the test dependency does not reach the target machines.

Adding any runtime dependency from outside the standard library would reverse this decision.
