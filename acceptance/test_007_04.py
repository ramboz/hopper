"""Slice 007-04: `hopper --version`."""

import json
import re
import subprocess
import sys

import pytest
from stand_ins import ROOT

PACKAGES = ["hosts/claude", "hosts/codex/plugins/hopper", "hosts/copilot"]
VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


@pytest.fixture
def nowhere(tmp_path):
    """A folder without git."""
    folder = tmp_path / "nowhere"
    folder.mkdir()
    return folder


# 1. `hopper --version`
def test_the_version(world, nowhere):
    for folder in (world.work, nowhere):
        assert world.run("--version", cwd=folder) == f"hopper {VERSION}\n"
    assert not world.log_path.parent.exists()


@pytest.mark.parametrize("package", PACKAGES)
def test_the_version_of_a_package(nowhere, package):
    done = subprocess.run([sys.executable, str(ROOT / package / "bin/hopper"), "--version"], cwd=nowhere, capture_output=True, text=True)
    assert (done.returncode, done.stdout) == (0, f"hopper {VERSION}\n"), done.stderr


# 2. One version everywhere.
def test_it_is_one_version():
    manifests = [p for p in ROOT.rglob("plugin.json") if p.parts[len(ROOT.parts)] in (".claude-plugin", ".codex-plugin", "hosts")]
    assert len(manifests) == 5 and {json.loads(p.read_text())["version"] for p in manifests} == {VERSION}
    assert re.search(r'^version = "(.*)"$', (ROOT / "pyproject.toml").read_text(), re.M)[1] == VERSION
    for folder in (".", *PACKAGES):
        lines = (ROOT / folder / "hopper/__init__.py").read_text().splitlines()
        assert [x for x in lines if "__version__" in x] == [f'__version__ = "{VERSION}"  # x-release-please-version']


# 3. What stays.
def test_the_commands_of_today(ready):
    assert "next slice: 001-01" in ready.run("status") and json.loads(ready.run("status", "--json"))["next"] == "001-01"
    out = ready.run("--help")
    assert "{run,status}" in out and "--version" in out
    assert "waiting for the owner" in ready.run("run", "--all")
    assert "nothing to start" in ready.run("run")


@pytest.mark.parametrize("args", [[], ["nxt"], ["run", "--host", "claude"], ["status", "next"], ["run", "next"]])
def test_other_wrong_words(ready, args):
    code = subprocess.run([sys.executable, "-m", "hopper", *args], cwd=ready.work, env=ready.env, capture_output=True, text=True)
    assert code.returncode == 2 and "usage: hopper" in code.stderr
    assert not ready.claims
