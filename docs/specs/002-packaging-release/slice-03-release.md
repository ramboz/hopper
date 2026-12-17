---
status: ready
---

# 002-03: Release with release-please and per-host zips

## Acceptance Criteria

1. `.github/release-please-config.json` uses `release-type: simple`, a `v` in the tag
   and no component, the same changelog sections as servo, and `extra-files` entries
   that bump the `version` in every committed `plugin.json`.
2. `.github/.release-please-manifest.json` is set so that the first release
   release-please proposes is `v0.1.0`.
3. `python3 scripts/build_release_zip.py --host <claude|codex|copilot> --version X.Y.Z`
   writes `dist/hopper-<host>-vX.Y.Z.zip` holding exactly that host's committed package,
   and refuses (exit 2) an unknown host or a version that doesn't match the
   `plugin.json` version.
4. `build_release_zip.py --smoke-test <zip>` extracts the zip to a temporary directory,
   checks its manifest and runs the CLI entry's `--help`, and exits non-zero if any
   step fails. Tests cover a good zip and a zip missing its manifest.
5. `.github/workflows/release.yml` runs release-please on pushes to `main`; when a
   release is created it builds, smoke-tests and uploads the three zips, and no alias
   zip.
6. Nothing in this slice creates a tag or release by hand; the first release appears
   only when the owner merges release-please's pull request.
