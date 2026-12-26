# Earlier decisions, and what became of them

Every decision made before the lean version, one line each. The files are in [docs/decisions/](../decisions/) and are not edited. Where a file's
status says something else, this list counts for the lean version on this branch. hopper v0 on `main` still follows its own decisions.

New decisions continue the numbering from 0005.

| Decision | What became of it |
|---|---|
| 0001 hopper is a separate, small dispatcher (never accepted) | Replaced by [0004](../decisions/adr-0004-hopper-runs-the-worker-behind-walls.md). It is still separate and small, but starts and pays for the worker itself |
| 0002 A claim is a branch, created by a push (never accepted) | Replaced by 0004, which keeps the claim as it was |
| 0003 hopper opens a draft for a run that passed | Kept in part: hopper publishes, not the worker, never by force and never uncommitted work. When it publishes, trying again, and what follows the draft are replaced by 0004 |

## Choices in the old release plan

[The plan for v0](../releases/hopper-v0.md) and specs 001 to 003 are history. These choices in them were the owner's:

| Choice | What became of it |
|---|---|
| Installs on Claude Code, Codex and Copilot CLI, released like servo | Kept for the released version. The lean version has no release yet, and its workers are Claude Code only |
| `jig check --strict` on hopper's pull requests | Replaced on the lean branches by the plan: no jig check. `servo` and `servo-review` are to guard `lean-pilot` |
| Work across several repos comes right after v0 | Parked until the path with one repo works, as in jig |
| servo records spending and holds the ceiling | Replaced by 0004: hopper does |
| Sandboxes are optional | Replaced by 0004: no worker without one |
