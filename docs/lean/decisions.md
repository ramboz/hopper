# Decisions, and which of them hold

Every decision, one line each. The files are in [docs/decisions/](../decisions/) and keep their text. Where a file's
status says something else, this list counts.

New decisions continue the numbering from 0011.

| Decision | What became of it |
|---|---|
| 0001 hopper is a separate, small dispatcher (never accepted) | Replaced by [0004](../decisions/adr-0004-hopper-runs-the-worker-behind-walls.md). It is still separate and small, but starts and pays for the worker itself |
| 0002 A claim is a branch, created by a push (never accepted) | Replaced by 0004, which keeps the claim as it was |
| 0003 hopper opens a draft for a run that passed | Kept in part: hopper publishes, not the worker, never by force and never uncommitted work. When it publishes, trying again, and what follows the draft are replaced by 0004 |
| [0004](../decisions/adr-0004-hopper-runs-the-worker-behind-walls.md) hopper runs the worker behind walls | Holds, apart from what 0005 to 0010 change |
| [0005](../decisions/adr-0005-a-stronger-model-after-two-tries.md) A stronger model after two tries | Holds |
| [0006](../decisions/adr-0006-a-project-may-open-local-ports.md) A project may open local ports | Holds |
| [0007](../decisions/adr-0007-a-test-environment-beside-the-worker.md) A test environment beside the worker | Replaced by 0008. The browser that hopper brought went with [slice 011-02](../specs/011-the-projects-own-test-environment/slice-02-browser-goes.md) |
| [0008](../decisions/adr-0008-the-project-starts-its-own-test-environment.md) The project starts its own test environment | Holds, built with [slice 011-01](../specs/011-the-projects-own-test-environment/slice-01-command.md) |
| [0009](../decisions/adr-0009-hopper-runs-a-commit-for-pictures.md) hopper runs a pushed commit to take pictures | Holds. It changes point 5 of 0004, and points 1 and 3 of 0008, for pictures only. Not built yet: [slice 011-03](../specs/011-the-projects-own-test-environment/slice-03-pictures.md) |
| [0010](../decisions/adr-0010-a-worker-may-be-copilot.md) A worker may be Copilot | Holds. It changes points 3 and 4 of 0004 for a project that asks for Copilot. Built with [slice 012-01](../specs/012-copilot-as-a-worker/slice-01-copilot-worker.md) |

## Older choices of the owner

They were made for the first version, together with specs 001 to 003:

| Choice | What became of it |
|---|---|
| Installs on Claude Code, Codex and Copilot CLI, released like servo | Kept: packages for all three are built. Workers are Claude Code, or Copilot CLI by [0010](../decisions/adr-0010-a-worker-may-be-copilot.md) |
| `jig check --strict` on hopper's pull requests | Replaced: there is no jig check any more. `servo` and `servo-review` judge instead |
| Work across several repos comes right after v0 | Parked until the path with one repo works, as in jig |
| servo records spending and holds the ceiling | Replaced by 0004: hopper does |
| Sandboxes are optional | Replaced by 0004: no worker without one |
