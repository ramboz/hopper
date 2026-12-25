---
status: accepted
---

# ADR-0015: No plugin system

## Context

tally is a small command-line expense log written in Python. It keeps every entry in a single file, with one JSON object per line, and it offers three commands: add records a new expense, list prints recorded entries, and report summarizes spending over a period. The whole program fits comfortably in one module and is maintained by one person who uses it every week to track household costs.

Recently, a request arrived asking whether tally could load user-written modules so that people could add their own report formats, export targets, or categories without editing the core code. The idea is reasonable on its face. Anyone who has used a tool that grows by accretion knows how quickly a small program acquires options that only one user needs, and a plugin mechanism looks like a way to keep those options out of the core.

Before accepting that, the maintainer needs to weigh what a plugin system would cost in a project this size. Tally currently has no configuration beyond the path to its data file, no stable internal interfaces, and no documentation of its internals beyond the code itself. Any extension point would immediately become a promise: once third parties depend on a hook, its signature and timing are part of the contract, and changing the core becomes a compatibility question. The requester's needs are also narrow. Each of the proposed extensions is a short function over the same entries, which means the real question is whether such functions belong in tally at all, and that is a question the maintainer can answer case by case by reading the code.

## Decision

tally has no extension points. A new feature is a change to tally.

## Options rejected

The first option was to discover plugins through Python's entry-point mechanism, so that any installed package could register a hook that tally would call at startup. This is the conventional way to build extensible Python tools, and it would let extensions ship independently. It was rejected because it makes behavior depend on the contents of the environment: the same command could report different results on two machines depending on what was installed. Plugin discovery would also need a decision about load order, since two extensions could register handlers for the same command. It would add packaging and version-resolution concerns to a program that is currently run as a single file.

The second option was to import every Python file found in a plugins directory next to the data file. This is simpler to set up than packaging, but it executes code that the user may not remember writing, and nothing in tally would limit what that code can do with the entries or the file. Because the directory is read at startup, a stray file could alter output without any visible change to the command line. A bug in one file would also surface as a crash in an unrelated command. The option was rejected for the same reason the first was: it turns the tool's behavior into a function of its surroundings.

## Consequences

Feature requests of this kind will be handled by changing tally directly. The maintainer will read each proposal against the existing three commands and decide whether it belongs in the core, which keeps the set of behaviors small enough to hold in one head. Users who need something tally does not do can write their own script that reads the data file, since the one-object-per-line format is simple to parse without tally's code. That path lives outside the project and carries no compatibility promise. Some people will find this slower than a plugin interface would be, and a few reasonable additions may wait longer than they otherwise would. The codebase stays readable, and the cost of each change is paid where it is made, rather than spread across an interface that must be maintained indefinitely.
