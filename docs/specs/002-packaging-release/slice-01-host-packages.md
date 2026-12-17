---
status: draft
---

# 002-01: Host packages from one source

Committed install packages for Claude Code, Codex and GitHub Copilot CLI, generated
from `hopper/` and `skills/` by `scripts/build_host_packages.py`.

## Acceptance Criteria

1. `python3 scripts/build_host_packages.py` writes `hosts/claude` (with
   `.claude-plugin/plugin.json`), `hosts/codex/plugins/hopper` (with
   `.codex-plugin/plugin.json`) and `hosts/copilot` (with `.plugin/plugin.json`), each
   holding the `hopper` package, a `hopper` CLI entry, the run-a-pass skill and LICENSE,
   and nothing from jig or servo.
2. The root marketplace and manifest files exist and point at those packages:
   `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (git-subdir
   `hosts/claude`), `.agents/plugins/marketplace.json` (local
   `./hosts/codex/plugins/hopper`), `.codex-plugin/plugin.json`, and
   `.github/plugin/marketplace.json` (`./hosts/copilot`).
3. Running the build twice gives byte-identical output.
4. `build_host_packages.py --check` exits 0 when the committed packages match the
   source, and exits 1 naming the file when a source file or a committed package file
   has been changed alone.
5. `scripts/validate_manifests.py` exits 0 on the committed manifests, and exits 1
   naming the file and field when a manifest is missing a required field, is not valid
   JSON, or when the `plugin.json` versions disagree.
6. In each package, the CLI entry runs `hopper claim --help` with exit 0 from a
   temporary copy of the package, outside the repository.
7. The skill for each host names that host's wake recipe (Claude Code Routines or
   `/loop`, Copilot CLI `/every`, Codex automations), and the Codex skill says a Codex
   automation may wake hopper but a pass cannot launch a Codex worker in v0.
8. `LICENSE` (MIT, Copyright (c) 2026 Julien Ramboz) is at the root and in each package.
