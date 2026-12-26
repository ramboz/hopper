---
status: accepted
---

# ADR-0033: JSON output is a contract

## Context

Other scripts read tally's JSON output. They parse it with their own code, often written once and rarely revisited, so every change to what tally prints becomes a change those scripts must absorb. Tally is a small command-line expense log. It stores one JSON object per line in a file and offers three commands: add, list, and report. Each command can print human-readable text for people at a terminal, or a `--json` form intended for programs.

Until now, both forms have been shaped by convenience. The text form has changed freely as the tool grew, and the JSON form has followed whatever the code happened to produce at the time. That is workable while only the author reads the output, but not once other tools depend on it. A change that looks harmless to the author, such as renaming a key or altering what a field means, can silently break a script that nobody on the project maintains or even knows about.

The problem concerns the shape of the output, not its content. Scripts need to know which fields they can rely on and what those fields mean, and they need a way to tell when the contract has changed. They also need room for growth: new information should be addable without breaking anything that already parses the output. The decision addresses those needs for every `--json` output.

## Decision

Every `--json` output is one object whose `"v"` is `1`. Amounts in it are integers in cents. Keys may be added; existing keys never change their meaning. Text output is for people and may change.

## Options rejected

**A bare list.** The simplest JSON output would be a top-level array of entries, which is what a list command naturally suggests. It reads cleanly and needs no wrapper. Its weakness is that an array has nowhere to put anything else. The moment a command needs to report a count, a total, or a continuation marker, the top-level shape must change, and every script that treated the output as an array breaks. Because this output is a contract, it should be an object from the start so that new keys can be added safely.

**A separate version flag.** Another option keeps the output unchanged and adds a flag such as `--json-version=2` for callers who want a newer shape. This leaves existing scripts untouched, but it multiplies what the project must maintain. Each version needs documenting, testing, and eventual removal, and callers must remember to pass the flag. It also says nothing about what counts as a breaking change. Placing the version inside every output lets a script check it on each run and makes the compatibility rule explicit, instead of splitting the tool into parallel formats.

## Consequences

Scripts can read `"v"` and fail clearly when they meet a version they do not understand. Keys may be added without any change to the version, so the tool can grow without breaking existing consumers, provided those consumers ignore keys they do not recognize. Existing keys keep their meaning for as long as the output stays at version 1, which means anyone changing the JSON must check whether an existing consumer depends on the field being altered. Amounts arrive as integer cents, so scripts can compute with exact values and never parse decimal strings. Text output carries no such promise, so scripts must request `--json` rather than parse what people see. The cost falls mainly on the author, who must treat every change to JSON output as a compatibility question.
