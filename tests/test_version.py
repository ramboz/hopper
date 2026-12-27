"""Slice 007-04: `hopper --version`, and plain words for the commands of 0.1."""

import json

import pytest
from conftest import ROOT, git

VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


def test_the_version_needs_no_git(world, tmp_path):
    assert world.run("--version", cwd=tmp_path) == f"hopper {VERSION}\n"
    assert f'__version__ = "{VERSION}"  # x-release-please-version\n' in (ROOT / "hopper/__init__.py").read_text()


@pytest.mark.parametrize("args,word", [(["next"], "`hopper status`"), (["claims"], "`hopper status`"), (["claim", "001-02"], "`hopper run`"),
                                       (["release", "001-02"], "`hopper/<slice>`"), (["run", "--all", "--once"], "`hopper.json`")])
def test_a_command_of_0_1(world, tmp_path, args, word):
    line, = world.run(*args, code=2, cwd=tmp_path).splitlines()
    assert word in line and "usage:" not in line


def test_a_claim_that_the_log_does_not_know_may_be_of_0_1(ready):
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    for args in (["run"], ["status"]):
        assert "001-01: claimed by another computer. hopper 0.1 may also have claimed it" in ready.run(*args)
    assert json.loads(ready.run("status", "--json"))["slices"][0]["reason"] == "hopper 0.1 may also have claimed it"
