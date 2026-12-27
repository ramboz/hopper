"""Slice 007-05: the guide for a new project closes two more ways around the tests."""

import json

import pytest
from stand_ins import ROOT

GUIDES = [ROOT / folder / "skills/setup/SKILL.md" for folder in (".", "hosts/claude")]
TODAY = {"servo.json", "hopper.json", "acceptance/**", ".github/**", "**/pyproject.toml", "**/conftest.py", "**/pytest.ini", "**/.pytest.ini",
         "**/pytest.toml", "**/.pytest.toml", "**/setup.cfg", "**/tox.ini", "**/ruff.toml", "**/.ruff.toml", "setup.py", ".venv", "pytest.py",
         "pytest/**", "**/sitecustomize.py", "**/*.dist-info/**", "**/*.egg-info/**"}


def example(guide):
    return json.loads(guide.read_text().split("```json\n")[1].split("```")[0])


# 1. and 4. The files.
@pytest.mark.parametrize("guide", GUIDES)
def test_the_example_keeps_these_files_from_a_worker(guide):
    assert TODAY | {"**/pyvenv.cfg", "**/.ignore"} <= set(example(guide)["owner_files"])


# 2. and 4. The option.
@pytest.mark.parametrize("guide", GUIDES)
def test_the_example_has_ruff_read_what_git_ignores(guide):
    assert example(guide)["checks"]["lint"] == ".venv/bin/ruff check --no-respect-gitignore . --extend-exclude acceptance"


# 3. and 4. The text. What it says about each is for the review to read.
@pytest.mark.parametrize("guide", GUIDES)
def test_the_text_names_them(guide):
    text = guide.read_text().split("- **`owner_files`**")[1].split("\n- **")[0]
    for name in ("`pyvenv.cfg`", "`.ignore`", "`.gitignore`", "--no-respect-gitignore", "`extend-exclude`"):
        assert name in text, name


def test_this_repo_keeps_to_it():
    servo = json.loads((ROOT / "servo.json").read_text())
    assert {"**/pyvenv.cfg", "**/.ignore"} <= set(servo["owner_files"]) and "--no-respect-gitignore" in servo["checks"]["lint"]
