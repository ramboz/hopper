---
status: accepted
---

# ADR-0024: Python 3.9 is the floor

## Context

tally is a small command-line expense log. It stores one JSON object per line in a plain text file and offers three commands: add, list, and report. The tool is written for a single household and is meant to run on whatever machine the household already has, rather than on a dedicated server or a managed environment.

The machines in question are not uniform. The desktop used for most bookkeeping runs a current distribution with a recent Python, but the home file server runs an older enterprise release whose system interpreter is 3.9. Laptops used when travelling have ranged from recent to several years old. Anyone who wants to run tally on a machine they already own should not need to install a new interpreter first, because that friction is the main reason people abandon small tools like this one.

Python's own support calendar also matters. Version 3.9 is past its upstream end-of-life date, so it is not a version we would pick for new work on its merits. It is the oldest interpreter that still covers every system we actually run, and dropping it would force an upgrade on a machine that otherwise has no reason to change. The install story stays simple this way, and the codebase can still use the language features that were available then.

The project has no third-party dependencies, so the standard library is the only thing constraining the version. Every standard library module tally imports is available on 3.9. The remaining question is syntax. The parser rejects unsupported constructs when a module loads, but only on the interpreter that runs it, so a contributor on a recent Python can write code that breaks on the older machines without any warning during development.

## Decision

tally runs on Python 3.9 and later. Syntax newer than 3.9 is not used.

## Options rejected

Requiring Python 3.12 or later, so the codebase could use match statements and the newer type parameter syntax. This was the most tempting alternative because the language has improved considerably in recent releases. It was rejected because it excludes the file server outright and would force an interpreter install on every laptop that is not already current. The syntax gained does not solve a problem tally currently has, since its command dispatch is a short dictionary lookup.

Supporting Python 3.8 as well. This would reach a few older systems, but 3.8 reached end-of-life before this decision was written, and the only machine that might need it already has 3.9. Keeping a second interpreter in the test matrix would cost more than the reach it buys.

Shipping a bundled executable so the interpreter version stops mattering. This removes the version question entirely, but it adds a packaging step, a build artifact that must be rebuilt for each platform, and an opaque binary in a tool whose appeal is that its data file is readable plain text. A binary also makes it harder to inspect what the tool did to the file. The cost is out of proportion to a problem that staying with a plain script avoids entirely.

## Consequences

Code review has to account for the version floor. A change that works on the author's machine can still fail on 3.9 if it uses newer syntax, and the parser will not flag that in the author's own environment, so checking against 3.9 is the only reliable way to confirm a change is safe. Anyone reviewing a patch will need to read it with that in mind, and the test setup needs access to a 3.9 interpreter.

The benefit is that anyone with a reasonably recent Python can run tally without installing anything new, and the file server keeps working without an upgrade. The cost is that several language features that would shorten parts of the code stay unavailable for as long as this stands, and some refactors will look more verbose than they need to be. If 3.9 stops covering the systems tally runs on, that will be a reason to reconsider, and that would be a separate decision.
