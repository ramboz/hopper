# Vision: gauge

> *gauge (noun): an instrument that shows a measure and changes nothing.*

## In one sentence

gauge tells you what your AI agents built, what it cost, and what is stuck, without touching anything.

## The problem

Agents that work while you are away leave their traces in many places: a log, branches, pull requests, check results, session files. Before you can decide what to do
next, you have to piece together which slices were built, how many tries they took, what they cost, and where somebody is waiting for you.

## What gauge does about it

- For each slice that hopper worked on: its state, its tries and its cost, from hopper's log and GitHub. This is `gauge report`.
- For the sessions that you run yourself: where the spending went, by project, activity, spec and slice. This is `gauge spend`, and it works today.

## Who it is for

One person with one or more projects that are built by agents, above all someone who uses hopper. gauge is of use without the other three tools too, but then it
only shows spending.

## Principles

1. **Read only.** gauge never writes to a project, a log or GitHub. It only keeps a cache of its own, so you can run it at any time.
2. **Unknown, never zero.** A cost that nobody reported, or work that can't be tied to a slice, is shown as unknown or `unattributed`. It is never left out in
   silence and never counted as nothing.
3. **No prices of its own.** An amount is what the agent's host reported, in the host's own unit. Units are never converted or added together.
4. **Private.** Spending and session logs belong to the owner. Reports never print the folder of a session.
5. **No screen of its own.** It prints tables for people and JSON for tools. Your agent shows them in the chat.

## Releases

gauge can also forecast whether a release will hold, with a colour and a list of what needs attention. That was made for release plans written with shaper.

## What gauge will not become

- Something that acts: it starts, stops, retries and merges nothing. That is hopper, and you.
- A judge of the work. That is servo.
- A web page, a service or a database.
- A report on people.

## How we know it works

After an unattended run, one command answers three questions, and each answer agrees with hopper's log and with GitHub: what was built, what did it cost, and
what is waiting for me?
