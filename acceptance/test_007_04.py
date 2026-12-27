"""Slice 007-04: `hopper --version`, and plain words for the commands of 0.1."""

import json
import re
import subprocess
import sys

import pytest
from stand_ins import ROOT, git

PACKAGES = ["hosts/claude", "hosts/codex/plugins/hopper", "hosts/copilot"]
VERSION = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
OLD = [(["next"], ["`hopper status`"]), (["next", "--verbose"], ["`hopper status`"]), (["claims"], ["`hopper status`"]),
       (["claim", "001-02"], ["`hopper run`"]), (["claim"], ["`hopper run`"]),
       (["release", "001-02"], ["`hopper/<slice>`"]), (["release"], ["`hopper/<slice>`"]),
       (["run", "--once"], ["`hopper run`", "`hopper.json`"]),
       (["run", "--once", "--host", "claude", "--budget-usd", "5"], ["`hopper run`", "`hopper.json`"]),
       (["run", "--host", "copilot", "--credits", "40", "--once"], ["`hopper run`", "`hopper.json`"])]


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


# 3. The commands of 0.1.
@pytest.mark.parametrize("args,words", OLD)
def test_a_command_of_0_1(ready, nowhere, args, words):
    old = "--once" if "--once" in args else args[0]
    for folder in (ready.work, nowhere):
        line, = ready.run(*args, code=2, cwd=folder).splitlines()
        assert old in line and "usage:" not in line and all(word in line for word in words), line
    assert not ready.claims and not ready.lines() and not ready.log


# 4. A claim that the log doesn't know.
def test_a_claim_that_the_log_does_not_know(ready):
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    why = "hopper 0.1 may also have claimed it"
    for args in (["run"], ["status"]):
        assert f"001-01: claimed by another computer. {why}" in ready.run(*args)
    row, = json.loads(ready.run("status", "--json"))["slices"]
    assert (row["state"], row["reason"]) == ("claimed by another computer", why) and row["next"].startswith("hopper leaves it alone")
    assert ready.claims == ["hopper/001-01"] and not ready.lines() and not ready.log


def test_a_claim_that_somebody_changed_has_no_such_reason(ready):
    ready.run()
    ready.plan({"more.txt": "x"})  # a commit that hopper never put on the branch
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    for args in (["run"], ["status"]):
        out = ready.run(*args)
        assert "001-01: changed by somebody" in out and "hopper 0.1" not in out


# 5. What stays.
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
