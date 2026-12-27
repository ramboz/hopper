---
status: accepted
---

# ADR-0025: `gauge report` reads hopper's log, and asks GitHub what became of it

Accepted on 2026-12-25 by the coordinator of the lean plan. The owner delegated accepting it within that plan: "I don't want to have to
approve every step until we have a usable e2e demo working that I can test on my projects."

## Context

hopper builds slices with nobody present ([hopper ADR-0004](https://github.com/ramboz/hopper/blob/v0-lean/docs/decisions/adr-0004-hopper-runs-the-worker-behind-walls.md)).
Afterwards the owner wants one command that says what was built, what waits for them and where, what is stuck and why, what it cost, and what isn't known.
[The plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md) gives that to gauge, "from hopper's log and GitHub".

hopper offers the same facts twice: as its log, `hopper/log.jsonl` in the project's shared `.git` folder, and as the output of `hopper status --json`, which
its spec 004 calls "for gauge". The four tools share files, git and GitHub, never code.

[ADR-0019](adr-0019-pegboard-spend-and-release-lens.md) says that the state of a slice isn't gauge's job. It was made when somebody was present for each slice.

## Decision

1. **gauge reads the log, and doesn't run `hopper status`.**
   - `hopper status` writes: it creates hopper's folder and its repository in `.git`, and fetches main into it. gauge would then change the project it reports on.
   - It needs hopper, a network and a valid `hopper.json` on main. The log can be read without any of them.
   - It gives one sum for each slice. The log has each try and each review, with its time, so they can be shown apart and for a time span.
2. **GitHub says what became of a pull request**, asked through `gh` with one call that only reads: draft or not, merged by whom and when, closed, the checks
   `servo` and `servo-review`, the labels `stuck` and `decision`. The log knows none of what the owner did after hopper ended, so where both speak, GitHub counts.
3. **The log is read with tolerance**, as hopper may change it. Unknown keys do no harm. Lines that are torn or of an unknown kind are counted and shown.
4. **What isn't known is said.** Without `gh`, a login or a network the report is made from the log, and says so. A run without a reported cost is never $0 and
   never added in silence: the sum reads "at least", and names the cap that hopper counts for it.
5. **The state of a slice that hopper built is gauge's job now.** This replaces that one limit of ADR-0019, for `gauge report` only. gauge still doesn't judge it.
6. **It works on the project whose folder you are in**, without the list of projects that `gauge spend` needs.

## Options rejected

- **Run `hopper status --json`**, for the reasons in point 1. What is lost: only hopper knows which slice comes next, why a ready one wasn't started, and whether
  a hopper is at work right now. Those are questions for `hopper status`.
- **Read both.** Two sources for the same tries and costs, and a rule for when they differ.
- **GitHub alone.** It has no costs but the one that hopper writes into a text, and nothing of a try that failed before the push.
- **Try hopper's lock files to see whether it is at work.** Whoever tries a lock holds it for a moment, and a hopper that comes by then would pass the slice over.

## Consequences

- The names in hopper's log are now something that another tool relies on. They stand at the top of hopper's `log.py`. If hopper renames one, gauge counts
  those lines as unknown and says so, and its report has less in it.
- The log is on one computer. Of a slice that another computer built, gauge knows the pull request, and says that tries and cost aren't known.
- Between a worker's start and its end the log can't tell a running hopper from a killed one. gauge says until when the run may last.
