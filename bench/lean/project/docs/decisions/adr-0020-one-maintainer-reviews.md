---
status: accepted
---

# ADR-0020: One maintainer reviews every change

## Context

`tally` began as a personal script for recording household expenses. It has since picked up a few other people who use it on shared machines and occasionally send patches. The project is small enough that the code fits in a handful of files: one module that reads and appends to the ledger file, one that parses command-line arguments, and one that produces the monthly report. Every entry in the ledger is a single JSON object on its own line, which makes the file easy to inspect by hand but also means that a bad edit can silently change the meaning of years of records.

Until now, changes landed on `main` with whatever review happened to occur. Some were read by a second person before merging; others were pushed directly by the maintainer after a quick test run. Nobody wrote down which practice applied, so contributors guessed. A couple of recent changes altered how the report groups entries, and neither author had a clear picture of how the other part of the code depended on the old behaviour. The problem was not carelessness but the absence of a shared expectation about who had looked at what before it reached the branch.

The project has one maintainer with limited time. Any review process has to be something that person can actually carry out for each change, not a ceremony that gets skipped when busy. The tool's users rely on the ledger staying correct, and the cost of a subtle mistake is paid later, often when the original change is no longer fresh in anyone's mind. Tests catch some of these problems, but the test suite covers add and list well and report only partially, so reading the change remains the main safeguard.

## Decision

A change is merged after the maintainer has read it.

## Options rejected

**Gate merges on an automated check alone.** A continuous-integration job running the test suite and a linter would catch syntax errors and regressions in the covered paths without anyone spending time on a change. We rejected this as the sole gate because the suite exercises the add and list commands thoroughly but leaves much of the report logic untested, and a green build says nothing about whether a change does what its author meant. Automation remains useful alongside reading the change, but it cannot replace it.

**Merge first and review afterward.** Contributors could push freely and the maintainer could read the history later. This keeps the branch moving, but it means that a faulty change to how entries are read or written is already on `main`, possibly already used by someone, before anyone has looked at it. Reverting the commit is easy, but the ledger file may already have been written in the new shape, and that is harder to undo.

**Require a second reviewer for every change.** This would spread the reading across more people. We did not adopt it because the project has one maintainer with limited time, and a requirement the maintainer cannot reliably meet would simply be skipped under pressure, which is close to the situation we already have, where review depends on who happens to be free.

## Consequences

Every change that reaches `main` will have been read by the maintainer, so the maintainer becomes the point through which all merges pass. Contributors will often wait for review, and a change that is easy to read will move through faster than one that is not. A single reader will sometimes miss a problem, even a careful one. The project accepts that in practice; the purpose of the decision is that reading is never skipped, not that every fault is caught. The maintainer should expect that cost to be real.

Reading each change also builds the maintainer's working knowledge of how entries are written, read and reported, which helps when a report behaves oddly months later. It also concentrates that understanding in one person. If that person is unavailable, nobody else can review changes, and merges stop until they return. For now the project accepts this, because no other contributor yet has the time or familiarity to take on the work.
