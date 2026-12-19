---
status: done
---

# 002-02: CI and commit-title gate

## Acceptance Criteria

1. `.github/workflows/ci.yml` runs on pull requests and on pushes to `main`, on
   Python 3.9 and 3.12, and fails if any of these fails: pytest, ruff (pinned to the
   version servo pins), `scripts/validate_manifests.py`, and
   `scripts/build_host_packages.py --check`.
2. The code under `hopper/` and `scripts/` runs on Python 3.9: the test suite passes
   there, and `pyproject.toml` declares `requires-python = ">=3.9"`.
3. `.github/workflows/pr-title.yml` fails a pull request whose title is not a
   conventional commit with a scope (types `feat`, `fix`, `perf`, `docs`, `chore`,
   `refactor`, `test`, `build`, `ci`; subject starting lowercase, no trailing period).
4. `.github/workflows/jig-check.yml` is unchanged, apart from the pinned `JIG_REF` and,
   by the owner's decision of 2026-12-19, `jig check --pr --strict`.
5. The workflows use the same action versions as servo `v1-poc`.
6. `.github/CODEOWNERS` covers the new workflow, release-please and marketplace files.
7. After the first push to `main`, the `CI` run on GitHub is green.
