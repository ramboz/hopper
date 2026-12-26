---
status: accepted
---

# ADR-0004: hopper runs the worker itself, behind walls

Accepted on 2026-12-25 by the coordinator of the lean plan. The owner delegated accepting it within that plan: "I don't want to have to
approve every step until we have a usable e2e demo working that I can test on my projects."

## Context

hopper v0 starts the command that servo v1 prints, trusts the result that servo v1 recorded, and then opens a draft. In the lean version servo
no longer starts, watches or pays for a run: it is a check on the pull request (servo ADR-0055). jig only guides (jig ADR-0090). So nobody is
left who starts a worker, limits what it spends, or keeps it away from the owner's logins.

The last one matters most. A worker of v0 runs as the owner and can read the owner's files, the GitHub login included. With that login it could push,
merge, or post servo's review status itself.

[The plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md) that the owner approved on 2026-12-25 gives these jobs to hopper. This
decision writes them down. [Spec 004](../specs/004-unattended-run/spec.md) makes them testable.

## Decision

1. **hopper takes a merged plan to a reviewed draft.** It picks the first `ready` slice on main that names its acceptance tests and that nobody has
   claimed, starts one worker, takes its commits over, publishes them, and asks for the check and the review.
2. **A claim is a branch.** hopper creates `hopper/<slice>` on the remote with a push that only succeeds if the branch doesn't exist yet. The
   server decides who was first. The worker's commits go on that branch, and deleting it releases the claim.
3. **hopper starts the worker itself:** `claude -p` with the jig plugin, a cap on its cost and a time limit, both from `hopper.json` on main.
   hopper also keeps a limit per day.
4. **The worker is walled in.** It gets its own clone, without a remote or a login. Claude Code's sandbox is on, the worker doesn't start
   without it, and no command can leave it. The file tools are held to the clone too. No hosts but those that `hopper.json` lists, none of the owner's settings,
   hooks, connectors or memory, and never `bypassPermissions`. `bench/walls/` has to show this before anything is built on it.
5. **hopper doesn't trust the clone.** It runs nothing from it, git hooks and git config included. It looks for secrets, for changes to the owner's
   files, and for changes to the settings of the tools (`servo.json` and `hopper.json` included), and pushes only if there are none. This decides what leaves the computer. It says nothing about whether the work is right.
6. **servo judges, on GitHub and by main's rules.** If the check or the review fails, a second worker gets the reasons. After that the pull
   request is labelled `stuck`, and hopper goes on with work that doesn't depend on it.
7. **The owner merges.** Only if `hopper.json` on main says `"merge": "auto"` does hopper ask GitHub to merge, once both checks are green, and never
   around a branch rule. The default is `"owner"`.

hopper never builds, judges, changes a slice's status, or accepts a plan or a decision. It is not a service: a run works through what is ready and ends.

## Options rejected

- **Keep starting what servo v1 prints.** Its readiness check, grants and spending ledger are what servo ADR-0055 removes.
- **Let the worker push and open the pull request.** It would need a login, and the review status means something only while it has none.
- **Run the worker in GitHub Actions from the start.** That needs a key or the owner's subscription token as a secret. The owner chose "My computer first".
- **A container from the start.** More to install for each project. It is the next step if the sandbox lets something through.
- **An open draft as the claim, a hidden ref, or no claim.** Rejected in ADR-0002 for reasons that still hold: a pull request comes after the work has
  started, a hidden ref can't be seen, and without a claim two hoppers build the same slice.

## Consequences

- **ADR-0001 is replaced.** What stays of it: hopper is a separate, small project, is not a service, and never judges or changes a status. What changes: it now
  requires a sandbox, limits spending, starts the worker without servo, and may ask GitHub to merge.
- **ADR-0002 is replaced.** The claim by a create-only push goes on as it was (point 2).
- **ADR-0003 stays in part.** hopper pushes and opens the draft, not the worker. It waits for the worker to end. It never forces a push, never
  pushes to the default branch, and never publishes uncommitted work. Replaced are:
  - the condition that servo recorded a pass before the push: servo now judges after it;
  - no retry: there is one;
  - that a killed run is never published: the next run goes on from the log and the claim;
  - never marking a draft ready or merging it: hopper marks it ready once both checks are green, and merges as in point 7.
- Work that no person has seen reaches the remote and runs in its GitHub Actions. Changes to workflows are refused before the push.
- The walls are those of one program. `bench/walls/` has to run again when Claude Code changes how its sandbox works.
- Anyone with write access can post the status `servo-review`. It holds only as long as the worker has no login.
- Workers are Claude Code only, on the owner's computer, with GitHub as the forge. Codex and Copilot as workers come later.
- The limit per day is kept on one computer. Two computers have a limit each.
- The code that served servo v1 and the version pins goes, with the commands that need it. hopper has at most 1050 lines of Python, without empty ones
  (700 in the first plan, then 900 and 950, which made a worker join unrelated lines to make room).
