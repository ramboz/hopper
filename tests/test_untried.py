"""Slice 007-02: an untried version of Claude Code is named."""

import json
import re

import pytest
from pathlib import Path

from hopper.walls import TRIED

ROOT = Path(__file__).resolve().parents[1]

LINE = f"the walls were last tried with Claude Code {TRIED}, and this is "


def test_tried_is_the_version_of_the_last_result():
    bench = (ROOT / "bench/walls/README.md").read_text()
    assert re.findall(r"^## Result, .*Claude Code (\d+\.\d+\.\d+)", bench, re.M)[0] == TRIED
    assert "`TRIED`" in bench


@pytest.mark.parametrize("version", ["2.1.326", "3.0.0"])
def test_another_version_is_named_and_run_goes_on(ready, version):
    ready.version(f"{version}-beta.1 (Claude Code)")
    out = ready.run()
    assert out.count(LINE + version) == 1 and out.index(LINE) < out.index("try 1 starts")
    assert LINE + version in ready.run("status").splitlines()
    data = json.loads(ready.run("status", "--json"))
    assert data["untried"] == LINE + version and data["missing"] == []


def test_it_is_named_also_if_something_else_is_missing(ready):
    ready.version("3.0.0")
    data = json.loads(ready.run("status", "--json", HOPPER_GH="/no/gh"))
    assert data["untried"] == LINE + "3.0.0" and len(data["missing"]) == 1


@pytest.mark.parametrize("text", [f"{TRIED} (Claude Code)", "2.1.325", "what?"])
def test_nothing_to_say(ready, text):
    ready.version(text)
    assert json.loads(ready.run("status", "--json"))["untried"] is None
    assert "last tried" not in ready.run("status")


@pytest.mark.parametrize("text", ["2.1.325", "what?", None])
def test_nothing_to_say_if_servo_gh_and_claude_are_all_refused(ready, text):
    none = {"HOPPER_SERVO": "/no/servo", "HOPPER_GH": "/no/gh"}
    if text is None:
        none["PATH"] = "/usr/bin:/bin"  # no `claude` at all
    else:
        ready.version(text)
    data = json.loads(ready.run("status", "--json", **none))
    assert data["untried"] is None and len(data["missing"]) == 3
    assert "next slice: " in ready.run("status", **none)
    out = ready.run(code=2, **none)
    assert "last tried" not in out and "jig" not in out
