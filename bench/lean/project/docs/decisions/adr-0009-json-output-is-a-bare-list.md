---
status: superseded
superseded_by: ADR-0033
---

# ADR-0009: JSON output is a bare list

## Context

Tally is a small command-line expense log written in Python. It keeps one JSON object per line in a plain text file and offers three commands: add, list, and report. Both list and report print a human-readable table, and both accept a `--json` flag so that scripts and shell pipelines can use the same information without parsing columns.

The first version of `--json` wrapped its output in a top-level object. The object held the expenses under a named key, alongside a few metadata fields. This seemed reasonable at the time because it left room to add fields later without changing the outer shape. In practice it meant every consumer had to reach into a key before iterating, so an ordinary `jq '.[]'` pipeline produced nothing useful, and a Python caller had to know the key name in advance. The metadata also duplicated information a caller could compute from the list itself, so the wrapper added indirection without adding meaning. Amounts were emitted as JSON numbers, which most parsers load as binary floating-point. Sums computed from those values drift, and different consumers made different choices about how to store them.

This note explains the replacement. The wrapper was judged wrong once several scripts had been written against it and its friction became clear. The decision above replaces it with a bare list and changes amounts to decimal strings.

## Decision

`--json` prints a bare list of objects without any wrapper, and amounts as decimal strings such as `"12.50"`.

## Options rejected

Keeping the wrapper and adding a version field was the first alternative. A version field would let the shape change deliberately, and a consumer could check it before reading. However, every consumer would still have to dig into a key before reading any data, which is the problem being fixed. The version field also solves a compatibility concern that no one had yet encountered. If an incompatible change becomes necessary later, versioning can be introduced then, when there is a concrete change to describe.

Emitting one JSON object per line with no enclosing list was the second alternative. This matches the format of the storage file, so it looks consistent with the rest of the project. However, a standard JSON parser cannot read the output as a single document, empty output is ambiguous, and any tool that expects an array must reassemble the lines first. That work would move onto every caller.

Keeping amounts as JSON numbers and documenting their precision was the third. Documentation does not change how a parser stores a value such as 12.50, so anyone summing the parsed values would still see drift. This option would only move the burden of correct handling onto readers, who would each have to discover the problem independently.

## Consequences

Callers can iterate the output directly. A plain array works with `jq '.[]'` and with ordinary Python loops, and no key name must be known before reading. Existing consumers written against the wrapper must change their access code once. The change is mechanical, since the list that used to sit under a key is now the entire document.

Amounts arrive as strings, so any caller that needs arithmetic must convert them explicitly. The conversion is then visible in the caller's own code rather than hidden inside the parser. Values such as `"12.50"` keep the exact digits the file holds, which avoids the drift described above.

The output no longer carries metadata. Anything that relied on fields in the old wrapper must obtain that information elsewhere, and the shape of `--json` output is now defined entirely by the list itself. The change is easy to see in the help text and in any notes accompanying a release, because the old shape no longer appears.
