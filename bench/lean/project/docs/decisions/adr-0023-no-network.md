---
status: accepted
---

# ADR-0023: tally never uses the network

## Context

`tally` is a small command-line expense log written in Python. It stores each expense as one line in a plain file that belongs to the person running it, and it offers three commands: `add` records an expense, `list` shows what has been recorded, and `report` summarizes spending. All three are expected to work on a laptop with no connection, on a train or a plane, or on a machine behind a firewall that forbids outbound traffic.

The log holds personal financial information. Its owner may not want a record of what they spent, when, or where to leave the machine, and a tool that quietly contacts a remote host would make that hard to guarantee. Even a request that carries no data reveals that the person uses the tool, and when.

Some expense data does originate elsewhere, such as statements exported from a bank or card account. The project needs a way to bring that data in without giving the tool its own connection to those systems. Data from elsewhere therefore arrives as a file that the person names, so the person decides what is read and when.

The question this record settles is not whether to support external data but how the tool gets it. Network access is the obvious mechanism and is common in tools of this kind, so the choice needs to be explicit. Without it, a future contributor could add a convenient fetch feature and quietly change the privacy and offline guarantees that people depend on.

## Decision

No command opens a network connection. Data from elsewhere comes from a file that the person names.

## Options rejected

**Fetching data on request.** A new command could call a service only when someone asks for it. This is the most tempting option because the user's action is explicit. It was rejected because it still requires a service that must keep running, an API key that has to be stored and rotated, and error handling for timeouts, rate limits, and changed response formats. It also tells the provider what the person does with the tool and when, which is the disclosure this project is trying to avoid.

**Background synchronization.** A small daemon could poll a bank periodically and append new expenses to the log. This was rejected more firmly. It opens connections the user never initiated, it must run continuously and survive reboots, and it turns a simple file into something that changes while nobody is looking at it. Its failures are also hard to notice from a terminal.

**A bundled provider client.** The project could ship adapters for specific banks or card issuers. Each adapter would need upkeep as providers change their interfaces, and each would add credentials and network code to what is meant to be a small program. A file-based import avoids that maintenance entirely.

## Consequences

Because no command opens a connection, the tool can be audited by reading its source and checked with a network monitor. Installing it requires no accounts, keys, or firewall exceptions. Development and testing happen offline, and tests need no stand-ins for remote services.

Data from other sources reaches the log only through files that the person names. That moves work onto the person, who must export statements from their bank, and the export format of each institution becomes a concern for whoever writes the reader. The project accepts that cost, because a file someone chose and can inspect is a clearer boundary than a live integration.

Anyone who wants automatic synchronization must do it outside this program, using their own tools to produce the file. That is a deliberate limit and will disappoint some users. Reversing it would change what people can rely on, so any proposal to add a connection should be judged as a decision in its own right, not as a convenience added to one command.
