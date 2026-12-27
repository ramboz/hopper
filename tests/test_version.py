"""Slice 007-04: `hopper --version`."""

import json

from conftest import ROOT

VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


def test_the_version_needs_no_git(world, tmp_path):
    assert world.run("--version", cwd=tmp_path) == f"hopper {VERSION}\n"
    assert f'__version__ = "{VERSION}"  # x-release-please-version\n' in (ROOT / "hopper/__init__.py").read_text()


def test_a_command_of_0_1_is_a_wrong_word_like_any_other(world):
    assert "usage: hopper" in world.run("next", code=2)
