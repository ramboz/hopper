"""A name for a project, seen from the command line. All data is invented."""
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
def gauge(tmp_path):
    def repo(folder, slug):
        docs = tmp_path / folder / "docs"
        for name, text in {f"releases/{slug}.md": f"# Release Plan: {slug}\n\n## Status\n\n`committed`\n",
                           "specs/007-cart/spec.md": f"---\nstatus: ready\nrelease: {slug}\n---\n",
                           "specs/007-cart/slice-01-items.md": "---\nstatus: ready\n---\n"}.items():
            (docs / name).parent.mkdir(parents=True, exist_ok=True)
            (docs / name).write_text(text)
        who = [x for k in ("name", "email") for x in ("-c", f"user.{k}=t@example.com")]
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], [*who, "commit", "-qm", "init"]):
            subprocess.run(["git", *args], cwd=tmp_path / folder, check=True)

    class Gauge:
        folder = tmp_path / "shop"

        def projects(self, *names):
            """The list of projects: acme/shop, acme/pay and acme/bare, with these names."""
            some = [{"id": f"acme/{x}", "path": str(tmp_path / x), **({} if n is None else {"name": n})}
                    for x, n in zip(("shop", "pay", "bare"), names)]
            (tmp_path / "config.json").write_text(json.dumps({"version": 1, "projects": some}))

        def __call__(self, *args, code=0, stdin=""):
            env = {**os.environ, "HOME": str(tmp_path / "home"), "XDG_CACHE_HOME": str(tmp_path / "cache"),
                   "GAUGE_CONFIG": str(tmp_path / "config.json"), "GAUGE_COST_PY": str(tmp_path / "cost.py"),
                   "SERVO_LEDGER": str(tmp_path / "none"), "GAUGE_JIG": "/nonexistent/jig"}
            r = subprocess.run([sys.executable, "-m", "gauge", *args], cwd=ROOT, env=env, input=stdin, capture_output=True,
                               text=True, timeout=60)
            assert r.returncode == code, r
            assert "Traceback" not in r.stderr, r
            return r.stdout if code == 0 else r.stderr

    for name in ("home", "bare"):
        (tmp_path / name).mkdir()
    repo("shop", "checkout")
    repo("pay", "cards")
    (tmp_path / "records.json").write_text(json.dumps([
        record(), record(project="acme/pay", session="s2", amount=0.5), record(project="other/thing", session="s3", amount=0.25),
        record(project="acme/bare", session="s4", amount=0.125)]))
    (tmp_path / "cost.py").write_text(COST.replace("RECORDS", repr(str(tmp_path / "records.json"))))
    it = Gauge()
    it.projects("Web shop", None, "Empty | one")
    return it


def test_spend_shows_the_name(gauge):
    text = gauge("spend", "--by", "project")
    assert "| Web shop | $1.50 |" in text and "acme/shop" not in text
    assert "| acme/pay |" in text and "| other/thing |" in text


def test_a_name_with_a_bar_doesnt_break_the_table(gauge):
    rows = [x for x in gauge("spend", "--by", "project").splitlines() if x.startswith("|")]
    [row] = [x for x in rows if "Empty" in x]
    assert "one" in row and "acme/bare" not in row
    assert len(re.split(r"(?<!\\)\|", row)) == len(re.split(r"(?<!\\)\|", rows[0]))


def test_status_shows_the_name_in_the_heading_and_the_list(gauge):
    text = gauge("status")
    assert "## Web shop" in text and "## acme/pay" in text
    line = next(x for x in text.splitlines() if "tier" in x and "checkout" in x)
    assert "Web shop" in line and "acme/shop" not in line
    assert "$1.50" in text.split("## Web shop")[1].split("## acme/pay")[0]


@pytest.mark.parametrize("args", [("spend",), ("spend", "--by", "project,release"), ("status",)])
def test_the_json_stays(gauge, args):
    named = gauge(*args, "--json")
    gauge.projects(None, None, None)
    assert named == gauge(*args, "--json") and "acme/shop" in named


@pytest.mark.parametrize("command", ["spend", "status"])
def test_project_takes_both(gauge, command):
    by_name, by_id = (gauge(command, "--project", x, "--json") for x in ("Web shop", "acme/shop"))
    data = json.loads(by_name)
    assert by_name == by_id and not any("Web shop" in w for w in data["warnings"])
    assert "acme/pay" not in by_name and "acme/shop" in by_name
    assert "Web shop" in gauge(command, "--project", "acme/shop")


def statusline(gauge, folder, *args):
    return gauge("statusline", *args, stdin=json.dumps({"cwd": str(folder), "workspace": {"project_dir": str(folder)}}))


def test_the_statusline(gauge):
    gauge.projects("Web shop", None, "Empty one")
    line = statusline(gauge, gauge.folder.parent / "bare", "--live")
    assert "Empty one" in line and "acme/bare" not in line


def test_the_statusline_before_there_is_a_line(gauge):
    line = statusline(gauge, gauge.folder)
    assert "Web shop" in line and "acme/shop" not in line


@pytest.mark.parametrize("names", [("", None, None), (7, None, None), (["Web"], None, None),
                                   ("Same", "Same", None), ("acme/pay", None, None), (None, None, "acme/shop")])
@pytest.mark.parametrize("command", ["spend", "status"])
def test_a_bad_name_is_an_error_in_the_list(gauge, names, command):
    gauge.projects(*names)
    assert "registry" in gauge(command, code=2)


def test_a_project_may_be_named_by_its_own_id(gauge):
    gauge.projects("acme/shop", None, None)
    assert "acme/shop" in gauge("spend", "--by", "project")
