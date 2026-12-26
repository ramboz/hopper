---
status: accepted
---

# ADR-0060: Semantic versions

## Context

`tally` is a small command-line expense log written in Python. It stores each expense as one JSON object per line in a plain text file and offers three commands: `add` appends an entry, `list` prints the stored entries, and `report` totals spending over a chosen period. The tool has one maintainer and a handful of people who call it from shell scripts and spreadsheets, so what it does for those callers matters more than how it is built internally.

Until now the project has had no version identifier. Releases were copied into a shared folder and named by date, which made it hard to tell whether one installation could read or script against another's output. Two incidents made this costly. A renamed flag in a tidy-up commit broke a cron job that one user had relied on for months. A reworded heading in the report output broke a parser that a colleague had written without telling anyone. In both cases the change looked harmless to its author, because nothing in a date-stamped release name signaled that anything users could see had moved.

The team needs a scheme that lets a reader decide from the version number alone whether an upgrade could break their scripts or their stored data. It also has to say plainly what the promise covers. The command line and the log's format are the surfaces other people build on, so the version number must protect them. Internal module layout, private helper functions, and the test suite are not promises to anyone, and they should be free to change without any version signal. Releases are cut by hand a few times a year, so the scheme must be simple enough to apply from memory without tooling.

## Decision

Versions follow semantic versioning. The command line and the log's format count as the public interface.

## Options rejected

**Calendar versioning.** Naming releases by year and month would have kept the date-stamped habit the project already had and given a clear sense of age. It fails the central need. A release in a new month says nothing about whether it breaks anything, so a user still has to read the changelog to learn whether an upgrade is safe. The scheme answers when a release was made, but users are asking whether it will break them.

**Unversioned releases identified by commit hash.** Pinning every build to its commit gives exact traceability and requires no judgment from the maintainer. A hash reveals nothing about compatibility, however, and it turns every commit into an apparent release, including commits that only touch tests. Users would have to compare hashes against a changelog to find which changes affected them, which is the work a version number exists to avoid.

**Staying in the 0.x range indefinitely.** Declaring the project unstable would let the maintainer change anything without consequence, which is the situation that caused the broken scripts. Pre-1.0 numbers do signal instability, but users treat them as noise and still depend on the commands. The label would not carry the promise, so it would not solve the problem.

## Consequences

Every release now requires a deliberate judgment about whether it changes the command line or the log's format, and the version number must follow from that judgment. Changes confined to internals can ship without a change to the public version, which keeps routine maintenance cheap. Some changes that look small will turn out to affect the public interface, such as a new default that alters what a script receives, and the maintainer has to recognize them before tagging a release.

Breaking changes will move the major number, which means the project will sometimes ship a major release that users must read about before adopting. Users who pin to a major version gain protection from surprises within it. Users who want the newest behavior will need to read release notes when the major number changes. The maintainer accepts slower, more careful release decisions in exchange for upgrades whose risk a reader can judge from the number alone.
