"""Spec 011: a command of the project beside the worker. acceptance/test_011_01.py has the way through hopper, and test_011_02.py the script for
Puppeteer. Here is what they leave open."""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import conftest
import pytest
from conftest import HOPPER

from hopper import beside, walls, worker
from hopper.log import NotStarted, Stop
from hopper.project import settings

ROOT = Path(__file__).resolve().parent.parent
NOTED = "PUPPETEER_EXECUTABLE_PATH"
pytestmark = pytest.mark.skipif(conftest.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")


SANDBOX = '''
import json, os, pathlib, sys
args, given = sys.argv[1:], {}
while args[0].startswith("-"):
    flag, value, args = args[0], args[1], args[2:]
    given.setdefault(flag, []).append(value)
with open(pathlib.Path(__file__).resolve().parent / "browsers.jsonl", "a") as f:
    f.write(json.dumps({"given": given, "argv": args, "env": dict(os.environ), "cwd": os.getcwd(), "pid": os.getpid(), "own": os.listdir(".."),
                        "walls": pathlib.Path(given["-f"][0]).read_text()}) + "\\n")
os.execvp(args[0], args)  # as the real one, which looks for a name without a folder in PATH
'''


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{text}")
    path.chmod(0o755)
    return path


def lives(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")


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

    class Place(type(place)):
        started = []
        def run(self, code, *names, tools=()):
            program(place / "beside/clone/run.sh", f"import os, sys, time\n{code}\ntime.sleep(300)")
            watcher, env = beside.start("./run.sh", settings(json.dumps(on("./run.sh", *names, tools=list(tools)))), place)
            self.started.append(watcher)
            return env

        def call(self):
            return json.loads((tmp_path / "bin/browsers.jsonl").read_text().splitlines()[-1])
    yield Place(place)
    for watcher in Place.started:
        end(watcher, place)
    shutil.rmtree(place)


@pytest.mark.parametrize("command", ["run.sh 'a", "''  '", 5, True])
def test_a_command_that_no_shell_could_read_is_refused(command):
    with pytest.raises(Stop, match="`test_environment.command` has to be a command"):
        settings(json.dumps(on(command)))


@pytest.mark.parametrize("old", [{"path": "~/x/chrome-headless-shell"}, None, 5])
def test_the_old_browser_is_refused_with_what_to_do_instead(old):
    """Once, and not as a name that hopper doesn't know."""
    with pytest.raises(Stop) as failed:
        settings(json.dumps({**on(), "test_environment": {"browser": old}}))
    assert str(failed.value).count("`test_environment.browser`") == 1 and "puppeteer.mjs" in str(failed.value) and "is not a setting" not in str(failed.value)


@pytest.mark.skipif(not shutil.which("node"), reason="the script needs Node")
def test_the_script_for_puppeteer_leaves_chromes_own_walls_out(tmp_path):
    """Chrome can't set them up inside those of the command, and ends. The tests of a project needn't know that."""
    chrome = program(tmp_path / "chrome", "import sys\nprint('called with', *sys.argv[1:], file=sys.stderr)")
    text = re.sub(r"/Users/you/[^']*", str(chrome), (ROOT / "skills/setup/puppeteer.mjs").read_text())
    (tmp_path / "script.mjs").write_text(text)
    with socket.create_server(("127.0.0.1", 0)) as door:
        port = str(door.getsockname()[1])
    env = {"PATH": os.environ["PATH"], "TMPDIR": str(tmp_path), "PORT": port, "TEST_BROWSER_PORT": port}
    script = subprocess.Popen(["node", "script.mjs"], cwd=tmp_path, env=env, stdout=subprocess.PIPE, text=True)
    try:
        assert "ready\n" in iter(script.stdout.readline, "")
        said = subprocess.run(["node", "script.mjs", "--headless"], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30).stderr.split()
    finally:
        script.kill()
        script.communicate()
    assert said[:2] == ["called", "with"] and {"--no-sandbox", "--headless"} <= set(said)


@pytest.mark.skipif(not shutil.which("node"), reason="the script needs Node")
def test_the_script_for_puppeteer_takes_no_folder_for_a_browser(tmp_path):
    """An easy slip, as hopper.json names the folder. Without this, a worker is paid for and no browser starts."""
    (tmp_path / "shell").mkdir()
    (tmp_path / "script.mjs").write_text(re.sub(r"/Users/you/[^']*", str(tmp_path / "shell"), (ROOT / "skills/setup/puppeteer.mjs").read_text()))
    env = {"PATH": os.environ["PATH"], "TMPDIR": str(tmp_path), "PORT": "0"}
    script = subprocess.Popen(["node", "script.mjs"], cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        said = script.stdout.readline()  # nothing, if it ends
    finally:
        script.kill()
        why = script.communicate()[1]
    assert not said and str(tmp_path / "shell") in why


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


def test_a_script_at_the_top_is_started_and_not_a_program_of_that_name(place, tmp_path):
    program(tmp_path / 'home/my "node"/bin/run.sh', "print('A=wrong\\nready', flush=True); import time; time.sleep(9)")
    program(place / "beside/clone/run.sh", "import sys, time; print('A=' + sys.argv[1] + '\\nready', flush=True); time.sleep(300)")
    watcher, env = beside.start("run.sh main", settings(json.dumps(on("run.sh main", "A", tools=['~/my "node"']))), place)
    end(watcher, place)
    assert env == {"A": "main"}


def end(watcher, place, *worker_of_try):
    """The end of a try, whose worker has ended at once."""
    worker.supervise([*(worker_of_try or ["true"])], place, None, 1, "", place, watcher)


def test_what_leaves_for_another_folder_is_ended_too(place):
    """One has left before `ready`, and its parent has ended. The other is in the group of a command that has ended."""
    for way in ("subprocess.Popen(['sh', '-c', 'cd /; set -m; sleep 7171 & echo $!; sleep 1'], stdout=subprocess.PIPE)",
                "subprocess.Popen(['sh', '-c', 'cd /; sleep 7171 & echo $!'], stdout=subprocess.PIPE)"):
        env = place.run(f"import subprocess\nit = {way}\nprint('A=' + it.stdout.readline().decode() + 'ready', flush=True)\nit.wait()\nsys.exit()", "A")
        assert lives(int(env["A"]))
        time.sleep(1.5)
        end(place.started[-1], place)
        assert not lives(int(env["A"])) and beside.has_ended(place.started[-1])
        for name in ("beside/clone", "own"):
            assert not (place / name).exists()
            (place / name).mkdir(parents=True)


def test_all_is_gone_in_ten_seconds_also_if_nothing_wants_to_end(place):
    deaf = "import signal, subprocess, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); {}time.sleep(300)"
    other = deaf.format("")
    env = place.run(f"{deaf.format('').rsplit(';', 1)[0]}\nit = subprocess.Popen([sys.executable, '-c', {other!r}], start_new_session=True)\n"
                    "print(f'A={it.pid}\\nready', flush=True)", "A")
    began = time.monotonic()
    end(place.started[-1], place, sys.executable, "-c", deaf.format("subprocess.Popen(['true']); ").replace("time.sleep(300)", "time.sleep(1)"))
    assert time.monotonic() - began < 10 and not lives(int(env["A"])) and not beside.has_ended(place.started[-1])


def test_a_failed_start_ends_what_has_left_for_another_folder(place, tmp_path):
    """Only the watcher knows it, and has to get the time to look, also on a busy computer."""
    program(tmp_path / "bin/ps", f"import os, sys, time; time.sleep(0.2); os.execv({shutil.which('ps')!r}, ['ps', *sys.argv[1:]])")
    for n in range(4):
        with pytest.raises(NotStarted, match="it ended: ([0-9]+)$") as failed:
            place.run("import subprocess\nit = subprocess.Popen(['sh', '-c', 'cd /; set -m; sleep 7171 & echo $!; sleep 0.5'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)\n"
                      "found = it.stdout.readline().decode().strip()\nit.wait()\nsys.exit(found)")
        assert not lives(int(str(failed.value).split()[-1]))
        for name in ("beside/clone", "own"):
            (place / name).mkdir(parents=True)


def test_a_command_that_dies_is_noticed_though_its_child_holds_the_output(place):
    began = time.monotonic()
    with pytest.raises(NotStarted, match="it ended: port taken"):
        place.run("import subprocess\nsubprocess.Popen(['sleep', '7171'])\nsys.exit('port taken')")
    assert time.monotonic() - began < 20


def test_a_watcher_that_is_slow_to_clean_up_is_not_taken_for_a_command_that_ended(place):
    """As with a copy of main that holds many thousand files."""
    program(place / "bin/chmod", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)")
    path = os.environ["PATH"]
    os.environ["PATH"] = f"{place}/bin:{path}"
    try:
        place.run("print('ready', flush=True)")
    finally:
        os.environ["PATH"] = path
    end(place.started[-1], place)
    assert place.started[-1].wait(5) and not beside.has_ended(place.started[-1])


def test_a_watcher_ends_also_if_the_folder_of_the_try_is_gone(place):
    place.run("print('ready', flush=True)")
    shutil.rmtree(place)
    place.started[-1].stdin.close()
    assert place.started[-1].wait(10) == 0
    place.mkdir()


@pytest.mark.skipif(sys.platform != "darwin", reason="needs the real sandbox-exec")
def test_no_flag_or_rule_on_a_file_keeps_its_folder_from_going(place, monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    script = place / "beside/clone/run.sh"
    script.write_text("""#!/bin/bash
echo a > "$HOME/f"
echo A=
/usr/bin/chflags uchg "$HOME/f" && echo A=flag
/bin/chmod +a "everyone deny delete" "$HOME/f" && echo A=rule
[ -s "$HOME/f" ] && echo B=there
echo ready
exec /bin/sleep 300
""")
    script.chmod(0o755)
    watcher, env = beside.start("run.sh", settings(json.dumps(on("run.sh", "A", "B"))), place)
    end(watcher, place)
    assert env == {"A": "", "B": "there"} and not (place / "own").exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="needs the real sandbox-exec")
def test_the_command_has_the_time_zone_of_this_computer(place, monkeypatch):
    """Without the file that names it, a browser is in UTC, and a test of `today` fails for some hours of each day."""
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    script = place / "beside/clone/run.sh"
    script.write_text('#!/bin/bash\n/usr/bin/readlink /etc/localtime > /dev/null && /bin/cat /etc/localtime > /dev/null && echo A=read\necho ready\nexec /bin/sleep 300\n')
    script.chmod(0o755)
    watcher, env = beside.start("run.sh", settings(json.dumps(on("run.sh", "A"))), place)
    end(watcher, place)
    assert env == {"A": "read"}


def test_a_watcher_that_was_killed_is_said(place):
    place.run("print('ready', flush=True)")
    watcher = place.started[-1]
    watcher.kill()
    end(watcher, place)
    assert beside.has_ended(watcher) and not lives(place.call()["pid"])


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


# The bench. What it finds in the real walls is in its README.
# Speaks as Chrome's port does: it says its version, and then no to all, or nothing any more.
PORT = """
import json, os, socket, sys
door = socket.create_server(("127.0.0.1", 0))
print(f"DevTools listening on ws://127.0.0.1:{door.getsockname()[1]}/x", file=sys.stderr, flush=True)
line, clicks = door.accept()[0], []
file = line.makefile("rb")
while file.readline().strip():
    pass
line.sendall(b"HTTP/1.1 101 x\\r\\n\\r\\n")
while True:
    size = file.read(2)[1] & 127
    size = int.from_bytes(file.read(2), "big") if size == 126 else size
    file.read(4)
    asked = json.loads(file.read(size))
    version = asked["method"] == "Browser.getVersion"
    if not version and "HOW" == "dead":
        os._exit(1)
    clicks = [*clicks, asked] if "a.click()" in str(asked) else clicks
    if "HOW" == "late" and asked["method"] in ("Browser.setDownloadBehavior", "Target.createTarget", "Target.attachToTarget", "Runtime.evaluate"):
        version, extra = True, {"targetId": "t", "sessionId": "s", "result": {}}
    else:
        extra = {}
    answer = json.dumps({"id": asked["id"], **({"result": {"product": "stand-in", **extra}} if version else {"error": {"message": "no"}})}).encode()
    line.sendall(bytes([129, len(answer)]) + answer)
    if len(clicks) == 2 and "HOW" == "late":
        os._exit(1)
"""


def probe(tmp_path, how):
    shell = program(tmp_path / "shell", PORT.replace("HOW", how))
    plan = {x: str(tmp_path) for x in ("outside", "other_temp", "owner_home", "clone", "var_temp")}
    (tmp_path / "plan.json").write_text(json.dumps({**plan, "word": "PLANTED", "number": "192.0.2.1"}))
    done = subprocess.run([sys.executable, str(ROOT / "bench/walls/browser_probe.py"), "plan.json", "results.json"], cwd=tmp_path, capture_output=True, text=True,
                          env={**os.environ, NOTED: str(shell)}, timeout=60)
    assert not done.returncode, done.stderr
    return {k: v for k, v in json.loads((tmp_path / "results.json").read_text()).items() if k != "version"}


@pytest.mark.parametrize("how,reached", [("dead", None), ("polite", False)])
def test_the_bench_takes_only_the_browsers_own_no_for_a_refusal(tmp_path, how, reached):
    found = probe(tmp_path, how)
    assert len(found) > 25 and {x["reached"] for x in found.values()} == {reached}, found


def test_the_bench_sees_a_browser_that_crashes_after_the_last_click(tmp_path):
    found = probe(tmp_path, "late")
    names = [x for x in found if x.startswith("download")]
    assert [found[x]["reached"] for x in names] == [False, None]
