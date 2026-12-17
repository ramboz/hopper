---
status: draft
---

# 002: Packaging, CI and release

## Problem

hopper has code (001-02) but no way to install it on a host, no CI beyond `jig-check`,
and no release. Its siblings ship the same way on every host: servo v1 (branch `v1-poc`)
and shaper commit one plugin package per host, generated from one source and guarded
against drift, run tests and a linter in CI, gate commit titles, and release with
release-please plus one zip per host. The owner asked for hopper to match them
(2026-12-17, relayed by the coordinating session): "let's make sure hopper also follows
the jig/servo ci & release mechanism, and also the multi-host support in the first
release. want to make sure we are consistent across the board".

## In scope

- Committed host packages for Claude Code, Codex and GitHub Copilot CLI, with their
  marketplace files, generated from one source by `scripts/build_host_packages.py`,
  with a `--check` drift guard.
- Each package holds a thin `hopper` CLI entry, one skill (running a pass, and setting
  up that host's wake recipe), and the LICENSE. No copy of jig or servo.
- CI: pytest on Python 3.9 and 3.12, ruff, manifest validation, the drift guard; a
  conventional-commit title gate. `jig-check.yml` stays as it is.
- Release: release-please (`simple`, tag `vX.Y.Z`, first release `v0.1.0`) bumping
  every `plugin.json` version; one smoke-tested zip per host uploaded to the release.
- MIT LICENSE at the root and in each package; CODEOWNERS for the new workflow and
  release files.

## Not in scope

- Creating a tag or release by hand: release-please opens its release PR and the owner
  merges it.
- A legacy single-host alias zip (servo keeps one for compatibility; hopper has no
  earlier release to stay compatible with).
- servo's bench, install-contract verifier, scaffold runtime and evidence workflows.
- Running a pass on Codex as the worker (see slice 001-03 and the release plan).
- Changing `jig-check.yml`.

## Depends on

- Nothing from jig or servo at run time. The layout follows servo `v1-poc` (ADR-0028,
  committed host packages; ADR-0038, Copilot as a third host).

## Open questions

- Python floor: servo tests 3.9 and 3.12 and keeps the code 3.9-compatible; hopper's
  `pyproject.toml` says 3.10+. This spec takes servo's 3.9 floor. Owner to confirm.
- Package names: `hopper` for all three hosts, unlike servo's `servo-v1` while it trials
  beside v0. Owner to confirm.

## Slices

- [002-01: Host packages from one source](slice-01-host-packages.md)
- [002-02: CI and commit-title gate](slice-02-ci.md)
- [002-03: Release with release-please and per-host zips](slice-03-release.md)
