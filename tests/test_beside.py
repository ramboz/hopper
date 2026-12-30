"""Slice 011-01: a command of the project beside the worker. acceptance/test_011_01.py has the way through hopper. Here is what that leaves open."""

import json
import os
import shutil
import tempfile
from pathlib import Path

import conftest
import pytest
from conftest import HOPPER
from test_browser import SANDBOX, lives, program

from hopper import beside, walls, worker
from hopper.log import NotStarted, Stop
from hopper.project import settings

pytestmark = pytest.mark.skipif(conftest.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")


def on(command="run.sh", *names, **more):
    return {**HOPPER, "local_servers": True, "test_environment": {"command": command, "env": list(names)}, **more}


@pytest.fixture
def place(tmp_path, monkeypatch):
    """The folder of a try, with an empty copy of main. `run(code, names…)` starts a script there."""
    program(tmp_path / "bin/sandbox-exec", SANDBOX)
    (tmp_path / "home/my \"node\"/bin").mkdir(parents=True)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin:{os.environ['PATH']}")
    monkeypatch.setenv("OWNERS", "secret")
    monkeypatch.setattr(walls, "owner_home", lambda: (tmp_path / "home").resolve())
    place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()
    for name in ("beside/clone", "own", "t"):
        (place / name).mkdir(parents=True)
    started = []

    class Place(type(place)):
        def run(self, code, *names, tools=()):
            program(place / "beside/clone/run.sh", f"import os, sys, time\n{code}\ntime.sleep(300)")
            watcher, env = beside.start("./run.sh", settings(json.dumps(on("./run.sh", *names, tools=list(tools)))), place)
            started.append(watcher)
            return env

        def call(self):
            return json.loads((tmp_path / "bin/browsers.jsonl").read_text().splitlines()[-1])
    yield Place(place)
    for watcher in started:
        worker.stop({watcher.pid: None}, place)
        watcher.communicate()
    shutil.rmtree(place)


@pytest.mark.parametrize("command", ["run.sh 'a", "''  '", 5, True])
def test_a_command_that_no_shell_could_read_is_refused(command):
    with pytest.raises(Stop, match="`test_environment.command` has to be a command"):
        settings(json.dumps(on(command)))


def test_a_command_and_a_browser_are_refused_together():
    both = {"command": "run.sh", "browser": {"path": "~/b/chrome-headless-shell-1/chrome-headless-shell"}}
    with pytest.raises(Stop, match="can't have both `command` and `browser`"):
        settings(json.dumps({**on(), "test_environment": both}))


def test_a_file_on_main_can_be_named_with_a_dot(place):
    wanted = settings(json.dumps(on("./scripts/../run.sh -v")))
    assert beside.command(wanted, {"run.sh": ""}) == "./scripts/../run.sh -v"
    for files in ({}, {"scripts/run.sh": ""}):
        with pytest.raises(NotStarted, match="isn't on main"):
            beside.command(wanted, files)


def test_what_no_environment_can_hold_counts_as_not_printed(place):
    with pytest.raises(NotStarted, match="it printed no ADDRESS: why not"):
        place.run("print('why not', file=sys.stderr, flush=True); print('ADDRESS=a\\0b\\nready', flush=True)", "ADDRESS")


def test_a_line_without_an_end_is_not_kept(place):
    """It has a minute to print, and could fill the memory."""
    assert place.run("print('x' * 50_000_000 + '\\nADDRESS=1\\nready', flush=True)", "ADDRESS") == {"ADDRESS": "1"}


def test_the_last_value_before_ready_counts(place):
    assert place.run("print('A=1\\nB=\\nA=2\\nready', flush=True)", "A", "B") == {"A": "2", "B": ""}


def test_a_command_that_cannot_be_started_is_said(place):
    with pytest.raises(NotStarted, match="it ended: "):
        place.run("sys.exit('no port')", "A")


def test_a_failed_start_leaves_no_process(place):
    with pytest.raises(NotStarted, match="it ended: no port"):
        place.run("sys.exit('no port')")
    assert not lives(place.call()["pid"])


def test_the_walls_get_folders_as_values_and_never_as_text(place):
    """A quote in the name of a folder would otherwise end the rule it stands in."""
    place.run("print('ready', flush=True)", tools=['~/my "node"'])
    call = place.call()
    assert '"node"' not in call["walls"] and any(x.endswith('/home/my "node"') for x in call["given"]["-D"])
    assert call["walls"].count('(subpath (param "T1"))') == 2 and "OWNERS" not in call["env"]


def test_the_watcher_gets_nothing_of_hoppers_environment(place, monkeypatch):
    given, popen = [], beside.subprocess.Popen
    monkeypatch.setattr(beside.subprocess, "Popen", lambda *args, **more: given.append(more.get("env")) or popen(*args, **more))
    place.run("print('ready', flush=True)")
    assert set(given[0]) == {"PATH"}
