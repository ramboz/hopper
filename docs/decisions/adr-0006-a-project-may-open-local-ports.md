---
status: accepted
---

# ADR-0006: a project may let its workers open local ports

Accepted on 2026-12-26 by the coordinator of the lean plan, whose step 6b names tests that start a server. The owner delegated accepting decisions within that plan (see
[ADR-0004](adr-0004-hopper-runs-the-worker-behind-walls.md)), and has not looked at this one yet.

## Context

ADR-0004, point 4, says of the worker: "No hosts but those that `hopper.json` lists". So a worker can't open a port, and a project whose tests start a server can't use hopper.

Claude Code's sandbox has one switch for this, `allowLocalBinding`, and it opens more than the tests need. Measured with it on: a worker reached what listens on the computer, got an answer from the
internet through a proxy that listens there, and could listen on an address that the local network reaches. Everything else stayed refused.

## Decision

`"local_servers": true` in main's `hopper.json` turns the switch on for that project. It is off by default. For such a project, this replaces the quoted sentence in ADR-0004. All else there stays.

- Only the owner can turn it on, as no worker may change `hopper.json`.
- The skill `setup` leaves it off, and turns it on only after the owner has read what it opens.
- Each try says that it is on.

## Options rejected

- **Leave it closed.** Many projects start a server in their tests, and would have to skip those or do without hopper.
- **On by default.** Most projects don't need it, and it opens what the owner may not think of.
- **Only the ports that the tests use.** The sandbox has no such setting.
- **A container.** It would close this properly, but is more to install for each project. It stays the next step, as in ADR-0004.

## Consequences

- With it on, the walls are only as good as the programs that listen on the owner's computer. One that reads files, runs commands or has a login, such as a development server, a database or Docker over the
  network, does so for a worker too.
- `bench/walls` measures both ways, and has to show that nothing else opens.
