"""Slice 007-02: an untried version of Claude Code is named."""

import json
import re

import pytest
from stand_ins import ROOT, a_slice

BENCH = (ROOT / "bench/walls/README.md").read_text()
TRIED = re.search(r"^## Result, .*Claude Code (\d+\.\d+\.\d+)", BENCH, re.M)[1]
NEWER = "{}.{}.{}".format(*TRIED.split(".")[:2], int(TRIED.split(".")[2]) + 19)
OLDER = "2.1.326"  # the oldest that hopper takes


def words(version):
    return f"the walls were last tried with Claude Code {TRIED}, and this is {version}"


# 1. `run` says it, and goes on.
@pytest.mark.parametrize("version", [NEWER, OLDER, "3.0.0"])
def test_run_names_it_and_goes_on(ready, version):
    ready.version(f"{version} (Claude Code)")
    out = ready.run()
    assert out.count(words(version)) == 1 and out.index(words(version)) < out.index("try 1 starts")
    assert "001-01: waiting for the owner" in out and len(ready.lines()) == 1


def test_run_says_it_once_also_if_a_slice_is_in_trouble(ready):
    ready.plan({"001-02": a_slice()})
    ready.version(f"{NEWER} (Claude Code)")
    ready.gh("if method == 'POST' and parts == ['pulls'] and len(data['pulls']) == 1: refuse('HTTP 502')")
    out = ready.run("run", "--all")
    assert "001-01 waits" in out and "try 1 starts" in out.split("001-01 waits")[1]
    assert out.count("the walls were last tried") == 1


# 2. `status` says it.
def test_status_names_it(ready):
    ready.version(f"{NEWER} (Claude Code)")
    out = ready.run("status")
    assert words(NEWER) in out.splitlines() and "next slice: 001-01, A discount" in out and "used today: " in out
    data = json.loads(ready.run("status", "--json"))
    assert data["untried"] == words(NEWER) and data["missing"] == [] and data["next"] == "001-01"


# 3. Nothing to say.
def test_the_version_that_was_tried(ready):
    ready.version(f"{TRIED} (Claude Code)")
    assert "last tried" not in ready.run("status")
    data = json.loads(ready.run("status", "--json"))
    assert "untried" in data and data["untried"] is None
    assert "last tried" not in ready.run()


@pytest.mark.parametrize("text", ["2.1.325 (Claude Code)", "what?"])
def test_a_version_that_is_refused(ready, text):
    ready.version(text)
    assert "last tried" not in ready.run(code=2) + ready.run("status")
    data = json.loads(ready.run("status", "--json"))
    assert data["untried"] is None and len(data["missing"]) == 1


# 4. The version belongs to the last result of the bench.
def test_the_version_is_that_of_the_last_result():
    assert re.search(rf'^TRIED = "{re.escape(TRIED)}"', (ROOT / "hopper/walls.py").read_text(), re.M)
    assert "`TRIED`" in BENCH
