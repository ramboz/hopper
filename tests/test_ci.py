"""Slice 002-02: CI and commit-title gate.

The workflows are read as text (no YAML parser in the standard library); AC 7, a green
run on GitHub, is checked after the push.
"""

import ast
import json
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"

# The versions servo v1-poc uses (ci.yml, pr-title.yml, release.yml).
SERVO_ACTIONS = {
    "actions/checkout": "v7",
    "actions/setup-python": "v6",
    "amannn/action-semantic-pull-request": "v5",
    "googleapis/release-please-action": "v4",
}
SERVO_RUFF = "ruff==0.15.17"


def text(name):
    return (WORKFLOWS / name).read_text()


def steps_run(workflow):
    return re.findall(r"^\s+run: (.+)$", workflow, re.M)


# AC 1: ci.yml on PRs and pushes to main, Python 3.9 and 3.12, four failing steps.
def test_ci_runs_on_prs_and_main_pushes_on_both_pythons():
    ci = text("ci.yml")
    assert re.search(r'^"on":\n  pull_request:\n  push:\n    branches: \[main\]$', ci, re.M)
    assert 'python-version: ["3.9", "3.12"]' in ci
    assert "fail-fast: false" in ci
    run = steps_run(ci)
    for command in ("python3 -m pytest", f"pipx run --spec {SERVO_RUFF} ruff check .",
                    "python3 scripts/validate_manifests.py",
                    "python3 scripts/build_host_packages.py --check"):
        assert any(r.startswith(command) for r in run), (command, run)
    assert "continue-on-error" not in ci and "|| true" not in ci


# AC 2: the code runs on Python 3.9 and pyproject says so.
def test_pyproject_declares_the_39_floor():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert re.search(r'^requires-python = ">=3\.9"$', pyproject, re.M)


def test_code_parses_as_python_39():
    for path in sorted([*ROOT.glob("hopper/*.py"), *ROOT.glob("scripts/*.py")]):
        ast.parse(path.read_text(), str(path), feature_version=(3, 9))


# AC 3: pr-title.yml requires a scoped conventional title.
def test_pr_title_gate():
    gate = text("pr-title.yml")
    assert "pull_request:" in gate
    assert "uses: amannn/action-semantic-pull-request@" in gate
    types = re.search(r"types: \|\n((?:\s+\w+\n)+)", gate).group(1).split()
    assert types == ["feat", "fix", "perf", "docs", "chore", "refactor", "test", "build", "ci"]
    assert "requireScope: true" in gate
    assert "subjectPattern: ^[a-z].*[^.]$" in gate


# AC 4: jig-check.yml is unchanged from the scaffold (fb21d40), apart from the pinned
# jig commit (bumped on every jig upgrade, AGENTS.md) and the owner's `--strict`
# (2026-12-19), which this test requires.
STRICT_STEP = """\
      # --strict: since jig beta.12 (spec 152) a missing review or TEETH_ENV is only a
      # warning without it. Owner decision, 2026-12-19: "Strict in hopper too".
      - name: jig check --pr --strict
        env:
          GITHUB_BASE_REF: ${{ github.base_ref }}
        run: python3 "$JIG" check --pr --strict
"""
SCAFFOLD_STEP = """\
      - name: jig check --pr
        env:
          GITHUB_BASE_REF: ${{ github.base_ref }}
        run: python3 "$JIG" check --pr
"""


def test_jig_check_is_unchanged():
    text = (WORKFLOWS / "jig-check.yml").read_text()
    assert text.count(STRICT_STEP) == 1
    masked, pins = re.subn(r"(?m)^  JIG_REF: [0-9a-f]{40}  # tag v\S+$",
                           "  JIG_REF: <pinned>", text.replace(STRICT_STEP, SCAFFOLD_STEP))
    assert pins == 1
    digest = hashlib.sha256(masked.encode()).hexdigest()
    assert digest == "6223d9c69b033fa253ec320fa9a1d48b1fb67dab629e7477b0c479c1fee404a4"


# AC 5: the new workflows use servo's action versions.
def test_actions_match_servo_versions():
    for name in ("ci.yml", "pr-title.yml", "release.yml"):
        path = WORKFLOWS / name
        uses = re.findall(r"uses: ([\w./-]+)@(\S+)", path.read_text())
        assert uses, name
        for action, version in uses:
            assert SERVO_ACTIONS.get(action) == version, (name, action, version)


# AC 6: CODEOWNERS covers the new workflow, release-please and marketplace files.
def test_codeowners_cover_release_and_marketplace_files():
    owners = (ROOT / ".github" / "CODEOWNERS").read_text()
    paths = {line.split()[0] for line in owners.splitlines() if line.strip()
             and not line.startswith("#")}
    for path in ("/.github/workflows/", "/.github/release-please-config.json",
                 "/.github/.release-please-manifest.json", "/.github/plugin/",
                 "/.claude-plugin/", "/.codex-plugin/", "/.agents/", "/scripts/"):
        assert path in paths, path


# AGENTS.md: "When upgrading jig, bump JIG_REF there and the marketplace ref in
# .claude/settings.json together." The workflow's tag comment, the marketplace ref and
# the Copilot and Codex install lines must all name one jig tag. (Whether JIG_REF's SHA
# is that tag's commit needs the network; check it with `git ls-remote` when bumping.)
def test_jig_pins_name_one_tag():
    workflow = (WORKFLOWS / "jig-check.yml").read_text()
    (pin,) = re.findall(r"(?m)^  JIG_REF: [0-9a-f]{40}  # tag (v\S+)$", workflow)
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text())
    source = settings["extraKnownMarketplaces"]["jig-v3"]["source"]
    assert source["repo"] == "ramboz/jig"
    assert source["ref"] == pin
    agents = (ROOT / "AGENTS.md").read_text()
    installs = re.findall(r"plugin marketplace add ramboz/jig#(\S+?)`", agents)
    assert len(installs) == 2 and set(installs) == {pin}, installs
