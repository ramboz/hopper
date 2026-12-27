"""The cached statusline, looked at from outside. Time is moved by a Python of its own, for all that it starts too (`python -I` as well), and by the age of the files."""
import json
import os
import shutil
import signal
import subprocess
import time
import venv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
SHIFT = """
import datetime, os, time
_by = float(os.environ.get("TEST_SHIFT") or open(@FILE@).read())  # the file, where the environment is cleaned
if _by:
    _time, _ns, _real = time.time, time.time_ns, datetime.datetime
    time.time = lambda: _time() + _by
    time.time_ns = lambda: _ns() + int(_by * 1e9)
    for _name in ("gmtime", "localtime", "ctime"):
        setattr(time, _name, lambda t=None, _f=getattr(time, _name): _f(time.time() if t is None else t))
    _strf = time.strftime
    time.strftime = lambda f, t=None: _strf(f, time.localtime() if t is None else t)
    class datetime_(_real):
        @classmethod
        def now(cls, tz=None):
            return super().fromtimestamp(time.time(), tz)
        @classmethod
        def utcnow(cls):
            return super().fromtimestamp(time.time(), datetime.timezone.utc).replace(tzinfo=None)
    datetime_.__name__ = datetime_.__qualname__ = "datetime"
    datetime.datetime = datetime_
"""
COST = """
import sys, time
from pathlib import Path
here = Path(__file__).resolve().parent
with open(here / "calls", "a") as f:
    f.write("x")
time.sleep(float((here / "sleep").read_text()))
sys.stdout.write((here / "records").read_text())
"""


def git(folder, *args):
    who = {f"GIT_{a}_{b}": "t@example.com" for a in ("AUTHOR", "COMMITTER") for b in ("NAME", "EMAIL")}
    subprocess.run(["git", *args], cwd=folder, check=True, capture_output=True, env={**os.environ, **who})


class Shop:
    def __init__(self, tmp):
        self.tmp, self.repo, self.fakes = tmp, tmp / "shop", tmp / "fakes"
        for path, text in {
            "docs/releases/checkout-v2.md": "# Release Plan: Checkout v2\n\n## Status\n\n`committed`\n",
            "docs/specs/007-cart/spec.md": "---\nstatus: ready\nrelease: checkout-v2\n---\n\n# 007: Cart\n",
            "docs/specs/007-cart/slice-01-items.md": "---\nstatus: done\n---\n\n# 007-01: Items\n",
            "docs/specs/007-cart/slice-02-totals.md": "---\nstatus: ready\n---\n\n# 007-02: Totals\n",
        }.items():
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / path).write_text(text)
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "init")
        venv.EnvBuilder(symlinks=True).create(tmp / "py")
        self.python, self.shift = str(tmp / "py/bin/python"), tmp / "shift"
        self.shift.write_text("0")
        (site,) = (tmp / "py/lib").glob("python*/site-packages")
        (site / "shifted_time.py").write_text(SHIFT.replace("@FILE@", repr(str(self.shift))))
        (site / "shifted_time.pth").write_text("import shifted_time\n")
        self.fakes.mkdir()
        (self.fakes / "cost.py").write_text(COST)
        (self.fakes / "calls").write_text("")
        (tmp / "config.json").write_text(json.dumps(
            {"version": 1, "projects": [{"id": "acme/shop", "path": str(self.repo)}]}))
        for name in ("home", "cache"):
            (tmp / name).mkdir()
        self.slow(0)
        self.spent(1.5)
        self.env = {**os.environ, "PATH": f"{tmp / 'py/bin'}{os.pathsep}{os.environ['PATH']}", "HOME": str(tmp / "home"), "XDG_CACHE_HOME": str(tmp / "cache"),
                    "GAUGE_CONFIG": str(tmp / "config.json"),
                    "GAUGE_COST_PY": str(self.fakes / "cost.py"), "GAUGE_JIG": "/nonexistent/jig",
                    "SERVO_LEDGER": str(tmp / "no-ledger"), "PYTHONIOENCODING": "utf-8"}

    def slow(self, seconds):
        (self.fakes / "sleep").write_text(str(seconds))

    def spent(self, usd):
        now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - 60))
        (self.fakes / "records").write_text(json.dumps({
            "v": 1, "kind": "spend", "host": "claude", "unit": "usd", "amount": usd, "at": now, "cwd": str(self.repo),
            "branch": "main", "session": "s1", "priced": "call", "activity": "implement", "activity_source": "tag",
            "spec": "007", "slice": "007-02", "item_source": "tag", "project": None, "release": None, "run_id": None,
            "agent": None, "skill": None, "model": "m", "tags": {}, "task": None}) + "\n")

    def calls(self):
        return len((self.fakes / "calls").read_text())

    def launch(self, *args, shift=0, folder=None, cwd=None):
        """Start the command, with its input, and don't wait for it."""
        self.shift.write_text(str(shift))
        p = subprocess.Popen([self.python, str(ROOT / "bin/gauge"), "statusline", *args], cwd=self.tmp,
                             env={**self.env, "TEST_SHIFT": str(shift)}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
        folder = str(folder or self.repo)
        p.stdin.write(json.dumps({"cwd": str(cwd or folder), "workspace": {"project_dir": folder}}).encode())
        p.stdin.close()
        p.stdin = None
        return p

    def ended(self, p):
        out, err = p.communicate(timeout=25)
        assert (p.returncode, err) == (0, b""), err
        return out.decode().rstrip("\n")

    def line(self, *args, **more):
        return self.ended(self.launch(*args, **more))

    def forget(self):
        """Take away all that was kept."""
        for top in ("cache", "home"):
            shutil.rmtree(self.tmp / top)
            (self.tmp / top).mkdir()

    def until(self, good, shift=0):
        """Call it as Claude Code does, until the line is as wanted."""
        end = time.time() + 15
        while time.time() < end:
            line = self.line(shift=shift)
            if good(line):
                return line
            time.sleep(0.3)
        raise AssertionError(f"still {line!r}")

    def cached(self, age=0):
        """A line that was worked out `age` seconds ago."""
        self.until(lambda x: x != EMPTY, shift=-age)
        seen = -1
        while seen != self.calls():  # until no refresh is running
            seen = self.calls()
            time.sleep(1.5)
        then = time.time() - age
        for top in ("cache", "home"):
            for path in (self.tmp / top).rglob("*"):
                try:
                    os.utime(path, (then, then))
                except FileNotFoundError:
                    pass
        return self.line(shift=-age)


EMPTY = "gauge · acme/shop · …"


@pytest.fixture
def shop(tmp_path):
    return Shop(tmp_path)


def test_live_prints_the_line_at_once(shop):
    assert shop.line("--live") == "gauge · checkout-v2 1/2 · ⚪ unknown · claude $1.50"


def test_the_first_call_doesnt_wait_and_the_line_comes_later(shop):
    shop.slow(5)
    start = time.time()
    assert shop.line() == EMPTY
    assert time.time() - start < 4.5
    assert shop.until(lambda x: x != EMPTY) == "gauge · checkout-v2 1/2 · ⚪ unknown · claude $1.50"


def test_a_fresh_line_is_printed_as_it_is_and_nothing_is_worked_out(shop):
    line = shop.cached(age=10 * 60)
    shop.spent(9)
    before = shop.calls()
    assert shop.line() == line
    time.sleep(1.5)
    assert shop.line() == line and shop.calls() == before


@pytest.mark.parametrize("age, words", [(20 * 60 + 10, "20m"), (2 * 3600 + 10, "2h")])
def test_an_old_line_shows_its_age_and_is_replaced(shop, age, words):
    line = shop.cached(age)
    shop.spent(2.5)
    shop.slow(5)
    start = time.time()
    assert shop.line() == f"{line} · {words}"
    assert time.time() - start < 4.5
    assert shop.until(lambda x: words not in x) == line.replace("$1.50", "$2.50")


@pytest.mark.parametrize("old", [False, True])
def test_only_one_refresh_runs_at_a_time(shop, old):
    shop.line("--live")
    once = shop.calls()
    shop.forget()  # `--live` may keep its line too
    if old:
        shop.cached(20 * 60 + 10)
    before = shop.calls()
    shop.slow(6)
    for p in [shop.launch() for _ in range(4)]:
        shop.ended(p)
    end = time.time() + 10
    while shop.calls() == before and time.time() < end:
        time.sleep(0.1)
    time.sleep(1)
    assert 0 < shop.calls() - before <= once


def test_the_refresh_outlives_a_killed_command(shop):
    shop.slow(2)
    p = shop.launch()
    shop.ended(p)
    try:
        os.killpg(p.pid, signal.SIGKILL)  # as Claude Code does: the command and all that is still attached to it
    except ProcessLookupError:
        pass
    end = time.time() + 12
    while shop.calls() == 0 and time.time() < end:
        time.sleep(0.1)
    before = shop.calls()
    assert before, "nothing is being worked out any more"
    end = time.time() + 12
    while (line := shop.line()) == EMPTY and time.time() < end:
        time.sleep(0.5)
    assert line != EMPTY and shop.calls() == before


def test_another_branch_has_its_own_line(shop):
    line = shop.cached()
    git(shop.repo, "switch", "-q", "-c", "other")
    assert shop.line() == EMPTY
    git(shop.repo, "switch", "-q", "main")
    assert shop.line() == line


def test_a_linked_worktree_doesnt_get_the_line_of_the_main_checkout(shop):
    line = shop.cached()
    tree = shop.repo / ".claude/worktrees/other"
    git(shop.repo, "worktree", "add", "-q", "-b", "other", str(tree))
    assert shop.line(cwd=tree) == EMPTY
    assert shop.line() == line


def test_outside_a_project_nothing_is_printed(shop):
    (shop.tmp / "elsewhere").mkdir()
    assert shop.line(folder=shop.tmp / "elsewhere") == ""
