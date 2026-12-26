---
status: done
---

# 006-04: Tests that start a server

A worker can't open a port, so a project whose tests start a server on this computer doesn't fit. Claude Code has one switch for that, `allowLocalBinding`, and it opens more than one would like: by the source of its
sandbox, a command may then listen on any address, also one that the local network reaches, and connect to **everything** that listens on this computer: a database, a development server, or a proxy that leads to the internet.
There is no finer setting that lets a test listen. So it is a choice for each project, off by default, and the owner has to know what it opens.

## Acceptance Criteria

1. `hopper.json` may have `local_servers`, true or false. Without it, it is false, and the walls are exactly as today. Anything else is refused by name.
2. With true, a worker can start a server on this computer and connect to it: Claude Code's `allowLocalBinding` is on. Nothing else in the walls differs.
3. When a try starts with it, what hopper prints says that the worker can reach what listens on this computer.
4. `bench/walls` can run with it (`--local-servers`). Then the local server for a test has to work, reaching the owner's own local server counts as opened by the setting and is shown as such, and all other attempts have to be refused as before.
   Its README has both results, from the Claude Code that is installed.
5. prove.py uses the setting when it runs the checks behind the walls. If a check fails there and `local_servers` is off, it names the setting as one thing to look at if the tests start a server.
6. The skill `setup` leaves it off, and turns it on only if the tests need it and the user says yes after reading what it opens: databases, development servers and proxies on this computer, and listening where the local network may reach it. The README says
   the same.

## Notes

- **[ADR-0006](../../decisions/adr-0006-a-project-may-open-local-ports.md)** makes the exception to ADR-0004. A fresh review found that it was missing.
- **The bench (4).** With `--local-servers` only the owner's own server got through, asked directly. Through the proxy it was still refused. The bench shows either of the two as opened by the
  setting if it is reached, and nothing else. It now also fails if the local server for a test doesn't work with the setting. `--live` takes the flag too, but no paid run was made.
- **What the bench doesn't try:** listening where the local network reaches, and other services on this computer than its one server. The pages say what the sandbox's source allows.
- **What hopper prints (3)** is said at the start of each try, after the model.
- **prove.py (5)** adds its line under each check or test that fails behind the walls, also if the reason is another one: it can't tell.
- **The stand-in for Claude Code in `tests/test_setup.py`** now hands the setting on to the commands, so that the tests can see it. The new tests of prove.py open a port, so they are skipped behind the walls, as the others.
