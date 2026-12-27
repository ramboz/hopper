"""The word tool in `gauge spend`, with a stand-in for jig's cost.py."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent


def record(**more):
    """A spend record as jig's cost.py prints it."""
    return {"v": 1, "kind": "spend", "host": "claude", "session": "s1", "at": "2026-12-01T10:00:00Z", "amount": 1.5, "unit": "usd",
            "model": "claude-sonnet-5-5", "agent": None, "skill": None, "activity": "implement", "activity_source": "tag",
            "item_source": "none", "spec": None, "slice": None, "release": None, "branch": "main", "project": "acme/shop",
            "cwd": None, "run_id": None, "priced": "call", "tags": {}, "task": "build", **more}


# cost.py's own options are what they are: any other one ends it with 2
COST = '''import argparse, json
p = argparse.ArgumentParser(allow_abbrev=False)
p.add_argument("--records", action="store_true"); p.add_argument("--since"); p.add_argument("--cache")
p.add_argument("--host", choices=["claude", "copilot", "codex"])
a = p.parse_args()
for r in json.load(open(RECORDS)):
    if a.host in (None, r["host"]):
        print(json.dumps(r))
'''


@pytest.fixture
def spend(tmp_path):
    (tmp_path / "home").mkdir()
    (tmp_path / "shop").mkdir()
    records = [record(), record(session="s2", amount=0.5, activity="review"),
               record(host="copilot", session="p1", amount=5, unit="credits"),
               {"v": 1, "kind": "unpriced", "host": "codex", "session": "x1", "project": "acme/shop"}]
    (tmp_path / "records.json").write_text(json.dumps(records))
    (tmp_path / "cost.py").write_text(COST.replace("RECORDS", repr(str(tmp_path / "records.json"))))
    (tmp_path / "config.json").write_text(json.dumps(
        {"version": 1, "projects": [{"id": "acme/shop", "path": str(tmp_path / "shop")}]}))
    env = {**os.environ, "HOME": str(tmp_path / "home"), "XDG_CACHE_HOME": str(tmp_path / "cache"), "COLUMNS": "200",
           "GAUGE_CONFIG": str(tmp_path / "config.json"), "GAUGE_COST_PY": str(tmp_path / "cost.py"),
           "SERVO_LEDGER": str(tmp_path / "none"), "GAUGE_JIG": "/nonexistent/jig"}

    def call(*args, code=0, command="spend"):
        r = subprocess.run([sys.executable, "-m", "gauge", command, *args], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        assert r.returncode == code, r
        return r.stdout if code == 0 else r.stderr
    return call


def test_the_json_has_tools(spend):
    data = json.loads(spend("--json"))
    assert "hosts" not in data
    assert {k: (v["total"], v["not_yet_priced"]) for k, v in data["tools"].items()} == {
        "claude": (2.0, 0), "copilot": (5, 0), "codex": (None, 1)}


@pytest.mark.parametrize("tool, total", [("claude", 2.0), ("copilot", 5)])
def test_one_tool(spend, tool, total):
    data = json.loads(spend("--tool", tool, "--json"))
    assert list(data["tools"]) == [tool] and data["tools"][tool]["total"] == total


def test_by_tool(spend):
    data = json.loads(spend("--by", "tool,activity", "--json"))
    assert data["by"] == ["tool", "activity"]
    assert [g["key"] for g in data["tools"]["claude"]["groups"]] == [
        {"tool": "claude", "activity": "implement"}, {"tool": "claude", "activity": "review"}]
    assert "| tool | activity |" in spend("--by", "tool,activity")


@pytest.mark.parametrize("form", ["--json", "--md"])
@pytest.mark.parametrize("old, new", [
    (["--host", "claude"], ["--tool", "claude"]), (["--host=copilot"], ["--tool=copilot"]),
    (["--by", "host"], ["--by", "tool"]), (["--by", "activity,host", "--host", "claude"], ["--by", "activity,tool", "--tool", "claude"])])
def test_the_old_words_give_the_same(spend, old, new, form):
    assert spend(*old, form) == spend(*new, form)


def test_the_help_shows_only_the_new_word(spend):
    text = spend("--help")
    assert "--tool" in text and "tool" in text.replace("--tool", "") and "host" not in text.lower()


def test_messages_say_tool(spend):
    text = spend("--by", "colour", code=2)
    assert "tool" in text and "host" not in text.lower()
    text = spend("--tool", "gemini", code=2)
    assert "--tool" in text


def test_the_other_commands_still_know_the_spending(spend):
    [project] = json.loads(spend("--json", command="status"))["projects"]
    assert project["spend"]["claude"]["amount"] == 2.0 and project["not_yet_priced"] == {"codex": 1}


def test_the_readme_and_the_skill_have_the_new_option():
    for page in ("README.md", "skills/gauge/SKILL.md"):
        text = (ROOT / page).read_text(encoding="utf-8")
        assert "--tool" in text and "`tool`" in text, page
        assert not re.search(r",\s*`host`\s*,", text), f"{page}: host is still in the list of columns"
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert '"tools"' in text and '"hosts": {' not in text
