"""Slice 007-01: what is missing is said before anything is claimed."""

import json
import shutil

import pytest
from conftest import git


def said(world, **env):
    """What `status` says is missing. `run` stops with the first of it, and claims and starts nothing."""
    missing = json.loads(world.run("status", "--json", **env))["missing"]
    out = world.run("status", **env).splitlines()
    assert [x for x in out if x in missing] == missing
    if missing:
        assert f"hopper stops: {missing[0]}" in world.run("run", code=2, **env)
        assert not world.claims and not world.lines()
    return missing


def test_without_gh(ready):
    assert said(ready, HOPPER_GH="/no/gh --an-option") == ["the command /no/gh is not found, so put `gh` in your PATH, or name it in $HOPPER_GH"]
    assert said(ready, HOPPER_GH="gh 'x")[0].startswith("$HOPPER_GH can't be read: ")


def test_without_claude(ready):
    (ready.bin / "claude").unlink()
    assert said(ready, PATH=f"{ready.bin}:/usr/bin:/bin") == ["the command claude is not found, so put Claude Code in your PATH"]


@pytest.mark.parametrize("text,code,words", [("2.1.325 (Claude Code)", 0, "is too old"), ("2.1", 0, "can't be read"),
                                             ("2.1.339 (Claude Code)", 1, "can't be read"), ("v2.1.339", 0, "can't be read")])
def test_the_version(ready, text, code, words):
    ready.version(text, code)
    wrong, = said(ready)
    assert words in wrong


def test_the_order(ready):
    ready.version("1.0.0")
    wrong = said(ready, TEST_PLATFORM="linux", HOPPER_JIG="/no/jig", HOPPER_SERVO="/no/servo", HOPPER_GH="/no/gh")
    assert [word in x for word, x in zip(("macOS", "jig, version 3", "/no/servo", "/no/gh", "too old"), wrong)] == [True] * 5


def test_another_plugin(ready):
    (ready.plugin / ".claude-plugin/plugin.json").write_text('{"name": "jig-v3"}')
    wrong, = said(ready)
    assert "is jig-v3, and hopper needs jig, version 3 or later" in wrong


@pytest.mark.parametrize("command", ["status", "run"])
def test_without_a_remote(world, command):
    git("init", "-q", "new", cwd=world.tmp)
    out = world.run(command, code=2, cwd=world.tmp / "new")
    assert "hopper stops: this project has no remote `origin`. hopper needs a project on GitHub: push it there first" in out
    assert "error:" not in out


@pytest.mark.parametrize("command", ["status", "run"])
def test_another_failure_of_git_keeps_its_words(world, command):
    (world.bin / "git").write_text(f'''#!/bin/sh
case "$*" in *"remote get-url"*) echo "fatal: something else" >&2; exit 128;; esac
exec {shutil.which("git")} "$@"
''')
    (world.bin / "git").chmod(0o755)
    assert "hopper stops: git remote: fatal: something else" in world.run(command, code=2)
