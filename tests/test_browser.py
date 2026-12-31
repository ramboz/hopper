"""Slice 008-01: tests that need a browser. `sandbox-exec` and the browser are stand-ins: only bench/walls, on a Mac, tries the browser's real walls."""

import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import conftest
import pytest
from conftest import HOPPER, ROOT

from hopper import browser, worker
from hopper.log import NotStarted, Stop
from hopper.project import settings

from test_setup import prove  # noqa: F401, I001

pytestmark = pytest.mark.skipif(conftest.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")
PATH = "~/browsers/chrome-headless-shell-test/chrome-headless-shell"
ON = {"local_servers": True, "test_environment": {"browser": {"path": PATH}}}
NOTED = "PUPPETEER_EXECUTABLE_PATH"

# Notes how it was called, and starts the program in its own place, as the real one does.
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
# Says what Chrome says, and has a child that doesn't care about a polite signal. `how` beside it changes that.
CHROME = '''
import os, pathlib, signal, subprocess, sys, time
how = pathlib.Path(__file__).resolve().parent / "how"
how = how.read_text() if how.exists() else ""
if "silent" in how:
    sys.exit("no display")
child = subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(300)"], start_new_session="apart" in how)
pathlib.Path("child").write_text(str(child.pid))
if "loose" in how:
    code = "import os, pathlib, time; os.fork() and os._exit(0); os.setsid(); pathlib.Path('loose').write_text(str(os.getpid())); time.sleep(300)"
    subprocess.run([sys.executable, "-c", code, os.getcwd()])
    while not os.path.exists("loose"):
        time.sleep(0.05)
if "stubborn" in how:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
print("some noise\\n\\nDevTools listening on ws://127.0.0.1:4242/devtools/browser/abc", file=sys.stderr, flush=True)
time.sleep(1 if "short" in how else 300)
'''


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{text}")
    path.chmod(0o755)
    return path


def until(what, seconds=5.0):
    end = time.monotonic() + seconds
    while not (found := what()) and time.monotonic() < end:
        time.sleep(0.05)
    return found


def lives(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z")


def family(call):
    """The browser of a call, and its child."""
    return [call["pid"], int(until(lambda: Path(call["cwd"], "child").exists() and Path(call["cwd"], "child").read_text()))]


@pytest.fixture
def home(tmp_path):
    """The owner's home, with a browser in it."""
    home = (tmp_path / "home").resolve()
    program(home / PATH[2:], CHROME)
    return home


@pytest.fixture
def beside(home, tmp_path, monkeypatch):
    """A helper as hopper starts it. `ask(…)` starts the script, `raw(…)` sends anything, and `calls()` are the browsers that were started."""
    class Beside:
        def __init__(self):
            self.place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()
            (self.place / "t/tmp").mkdir(parents=True)
            self.scripts = []
            self.helper, self.env = browser.start(home / PATH[2:], settings(json.dumps({**HOPPER, **ON})), self.place, self.place / "t")
            self.script = Path(self.env[NOTED])
            self.port, self.key = int(re.search(r'PeerPort => (\d+)', self.script.read_text())[1]), re.search(r'key => "(\w+)"', self.script.read_text())[1]

        def ask(self, *args):
            self.scripts.append(subprocess.Popen([str(self.script), *args], stderr=subprocess.PIPE, text=True, env={}, start_new_session=True))
            return self.scripts[-1]

        def works(self, *args):
            script = self.ask(*args)
            assert script.stderr.readline() == "DevTools listening on ws://127.0.0.1:4242/devtools/browser/abc\n"
            return script

        def refused(self, *args):
            script = self.ask(*args)
            said = script.communicate(timeout=20)[1]
            assert script.returncode == 1 and "DevTools" not in said and said.strip()
            return said

        def raw(self, data, more=b""):
            """What the helper answers to these bytes, and how long that took."""
            began = time.monotonic()
            with socket.create_connection(("127.0.0.1", self.port), 20) as line:
                try:
                    line.sendall(data)
                    got = line.recv(5000)
                except ConnectionError:
                    got = b""
            return got, time.monotonic() - began

        def calls(self):
            path = tmp_path / "bin/browsers.jsonl"
            return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []

    program(tmp_path / "bin/sandbox-exec", SANDBOX)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin:{os.environ['PATH']}")
    beside = Beside()
    yield beside
    for script in beside.scripts:
        script.kill()
        script.communicate()
    worker.stop({beside.helper.pid: None}, beside.place)
    beside.helper.communicate()
    shutil.rmtree(beside.place)


@pytest.fixture
def project(ready, home, monkeypatch):
    """A project whose hopper.json asks for the browser, and a hopper that takes `home` for the owner's."""
    monkeypatch.setattr(conftest, "QUICK", f"import pathlib, hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(home)!r})\n" + conftest.QUICK)
    program(ready.bin / "sandbox-exec", SANDBOX)
    ready.setting(**ON)
    return ready


# 1. The setting.
def test_the_setting():
    assert settings(json.dumps(HOPPER))["test_environment"] == {}
    assert settings(json.dumps({**HOPPER, "test_environment": {}}))["test_environment"] == {}
    assert settings(json.dumps({**HOPPER, **ON}))["test_environment"] == {"browser": {"path": PATH, "env": NOTED}}
    named = {**HOPPER, **ON, "test_environment": {"browser": {"path": PATH, "env": "CHROME_2"}}}
    assert settings(json.dumps(named))["test_environment"]["browser"]["env"] == "CHROME_2"


@pytest.mark.parametrize("more,words", [
    ({"test_environment": None}, "`test_environment` has to be"), ({"test_environment": []}, "`test_environment` has to be"),
    ({"test_environment": {"android": {}}}, "`test_environment.android` is not a setting"),
    ({"test_environment": {"browser": PATH}}, "`test_environment.browser` has to be"),
    ({"test_environment": {"browser": {}}}, "`test_environment.browser.path` has to be"),
    ({"test_environment": {"browser": {"path": PATH, "args": []}}}, "`test_environment.browser.args` is not a setting"),
    ({"local_servers": False}, "`test_environment.browser` needs `local_servers`"),
    *(({"test_environment": {"browser": {"path": path}}}, "`test_environment.browser.path` has to be") for path in (
        1, "", "chrome-headless-shell", "~/chrome-headless-shell", "~/bin/chrome-headless-shell", "~/chrome-headless-shell-1/chrome",
        "~/chrome-headless-shell-1/../chrome-headless-shell")),
    *(({"test_environment": {"browser": {"path": PATH, "env": env}}}, "`test_environment.browser.env` has to be") for env in (
        1, None, "", "chrome", "A-B", "A B", "A\n", "PATH", "HOME", "TMPDIR", "GIT_CONFIG_COUNT", "SHELL"))])
def test_a_wrong_setting_is_refused_by_name(more, words):
    with pytest.raises(Stop) as e:
        settings(json.dumps({**HOPPER, **ON, **more}))
    assert words in str(e.value) and "Traceback" not in str(e.value)


@pytest.mark.parametrize("more", [{}, {"test_environment": {}}, {"test_environment": {"browser": None}}])
def test_without_it_nothing_more_is_started(ready, more):
    ready.setting(local_servers=True, **more)
    program(ready.bin / "sandbox-exec", SANDBOX)
    ready.act("import json; write('seen.json', json.dumps([sorted(os.listdir('..')), sorted(os.listdir('../t/tmp'))])); build()")
    out = ready.run()
    assert "browser" not in out and NOTED not in ready.lines()[0]["env"]
    seen = json.loads(conftest.git("show", "hopper/001-01:seen.json", cwd=ready.bare))
    assert seen[0] == ["clone", "t"]


def test_the_walls_of_the_worker_are_the_same_with_it(project):
    project.run()
    with_it = project.lines()[0]
    project.setting(local_servers=True)
    project.plan({"001-02": conftest.a_slice()})
    project.run()
    without = project.lines()[1]
    place = [re.search(r"/private/tmp/hop\w+|/tmp/hop\w+", x["cwd"])[0] for x in (with_it, without)]
    assert [x.replace(place[0], "") for x in with_it["argv"]] == [x.replace(place[1], "") for x in without["argv"]]
    assert set(with_it["env"]) - set(without["env"]) == {NOTED}


# 2. What this computer lacks.
def missing(world):
    found = json.loads(world.run("status", "--json"))
    assert found["next"] == "001-01"  # and all the rest
    assert found["missing"] and f"hopper stops: {found['missing'][0]}" in world.run("run", code=2)
    assert not world.claims and not world.lines()
    return found["missing"]


def test_nothing_is_missing(project):
    assert json.loads(project.run("status", "--json"))["missing"] == []


@pytest.mark.parametrize("change,words", [
    (lambda path: path.unlink(), "isn't there"), (lambda path: path.chmod(0o644), "can't be run"),
    (lambda path: shutil.rmtree(path.parent), "is not a folder"),
    (lambda path: (path.parent / ".ssh").mkdir() or path.parents[2].joinpath(".ssh").symlink_to(path.parent / ".ssh"), "~/.ssh"),
    (lambda path: path.parent.rename(path.parents[2] / "all") and path.parent.symlink_to(path.parents[2] / "all"), "chrome-headless-shell")])
def test_a_browser_that_is_missing_is_said(project, home, change, words):
    change(home / PATH[2:])
    wrong, = missing(project)
    assert words in wrong and "test_environment.browser" in wrong


def test_a_browser_outside_the_home_is_said(project, tmp_path):
    path = program(tmp_path.resolve() / "chrome-headless-shell-x/chrome-headless-shell", CHROME)
    project.setting(**{**ON, "test_environment": {"browser": {"path": str(path)}}})
    assert "home" in missing(project)[0]


def test_without_sandbox_exec(project):
    (project.bin / "sandbox-exec").unlink()
    if not shutil.which("sandbox-exec"):  # on a Mac there is another one
        assert "sandbox-exec" in missing(project)[0]


# 3. From inside.
def test_the_script_says_what_chrome_says(beside):
    beside.works("--headless", "about:blank")


def test_six_at_once_each_with_a_folder_of_its_own(beside):
    scripts = [beside.works() for _ in range(6)]
    assert len({x["cwd"] for x in beside.calls()}) == 6
    assert "six" in beside.refused()
    scripts[0].kill()
    assert until(lambda: beside.ask().stderr.readline().startswith("DevTools"))


# 4. The end of a browser.
@pytest.mark.parametrize("how", ["", "stubborn", "apart"])
@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGKILL])
def test_when_the_script_ends_its_browser_goes(beside, home, how, number):
    (home / PATH[2:]).with_name("how").write_text(how)
    script = beside.works()
    call, = beside.calls()
    pids = family(call)
    assert all(map(lives, pids))
    os.killpg(script.pid, number)
    assert until(lambda: not any(map(lives, pids)) and not Path(call["cwd"]).exists())


def test_a_script_that_ends_while_the_browser_starts(beside, home):
    slow = home / PATH[2:]
    slow.write_text(slow.read_text().replace('print("some noise', 'time.sleep(60); print("some noise'))
    script = beside.ask()
    assert until(beside.calls)
    pids = family(beside.calls()[0])
    script.kill()
    assert until(lambda: not any(map(lives, pids)))


def test_when_the_browser_ends_the_script_ends_too(beside, home):
    (home / PATH[2:]).with_name("how").write_text("short")
    script = beside.works()
    pids = family(beside.calls()[0])
    assert script.wait(6) == 0 and until(lambda: not any(map(lives, pids)))


def test_what_cut_its_ties_goes_too(beside, home):
    """It is found by the browser's folder in its command."""
    (home / PATH[2:]).with_name("how").write_text("loose")
    script = beside.works()
    folder = beside.calls()[0]["cwd"]
    loose = int(until(lambda: Path(folder, "loose").exists() and Path(folder, "loose").read_text()))
    assert lives(loose)
    script.kill()
    assert until(lambda: not lives(loose))


def test_a_browser_that_does_not_start_is_said(beside, home):
    (home / PATH[2:]).with_name("how").write_text("silent")
    assert "no display" in beside.refused()


# 5. The end of a try.
USES = """
script = subprocess.Popen([os.environ["PUPPETEER_EXECUTABLE_PATH"], "--headless"], stderr=subprocess.PIPE, text=True, start_new_session=True)
assert any(line.startswith("DevTools") for line in script.stderr)  # Perl may complain about the language first
"""


def left(world):
    calls = world.lines("browsers.jsonl")
    assert calls
    return [pid for call in calls for pid in [call["pid"]] if lives(pid)] + [x["cwd"] for x in calls if Path(x["cwd"]).exists()]


def test_nothing_is_left_when_the_worker_ends(project):
    project.act(USES + "build()")
    assert "waiting for the owner" in project.run() and not left(project)


def test_nothing_is_left_before_hopper_goes_on(project):
    """The first try leaves its browser open. The second one looks for that and for the helper."""
    project.act(USES + f"""
calls = [json.loads(x) for x in open({str(project.bin / "browsers.jsonl")!r})]
if len(calls) > 1:
    place = os.path.dirname(calls[0]["cwd"])
    write("seen.txt", str([os.path.exists(place), place in subprocess.run(["ps", "-axwwo", "command="], capture_output=True, text=True).stdout]))
    build()
""")
    project.run("run", "--all")
    assert conftest.git("show", "hopper/001-01:seen.txt", cwd=project.bare).strip() == "[False, False]"


def test_a_helper_that_cannot_be_set_up_does_not_stay(home, tmp_path, monkeypatch):
    program(tmp_path / "bin/sandbox-exec", SANDBOX)
    monkeypatch.setenv("PATH", f"{tmp_path}/bin:{os.environ['PATH']}")
    started, popen = [], subprocess.Popen
    monkeypatch.setattr(browser.subprocess, "Popen", lambda *args, **more: started.append(popen(*args, **more)) or started[-1])
    (tmp_path / "t/tmp/browser").mkdir(parents=True)  # where the script goes
    with pytest.raises(NotStarted):
        browser.start(home / PATH[2:], settings(json.dumps({**HOPPER, **ON})), tmp_path, tmp_path / "t")
    monkeypatch.undo()
    assert not lives(started[0].pid)


def test_nothing_is_left_at_the_time_limit(project, home):
    (home / PATH[2:]).with_name("how").write_text("stubborn apart")
    project.setting(**ON, minutes=0.05)
    project.act(USES + "time.sleep(300)")
    assert "ran out of time" in project.run() and not left(project)


def test_nothing_is_left_after_a_signal(project):
    project.act(USES + "time.sleep(300)")
    hopper = subprocess.Popen([sys.executable, "-c", conftest.QUICK, "run"], cwd=project.work, env=project.env, stdout=subprocess.PIPE, start_new_session=True)
    assert until(lambda: project.lines("browsers.jsonl"), 60)
    family(project.lines("browsers.jsonl")[0])
    os.killpg(hopper.pid, signal.SIGINT)  # as a terminal does
    hopper.communicate(timeout=60)
    assert not left(project)


def test_if_hopper_is_killed_the_helper_ends_its_browsers(project):
    project.act(USES + "time.sleep(300)")
    hopper = project.start("run")
    assert until(lambda: project.lines("browsers.jsonl"), 60)
    pids = family(project.lines("browsers.jsonl")[0])
    hopper.kill()
    hopper.communicate()
    assert until(lambda: not any(map(lives, pids)))
    project.act("build()")
    project.run()  # and this stops the worker
    assert not left(project)


@pytest.mark.skipif(not shutil.which("lsof"), reason="what has cut all ties is found with it")
def test_if_the_helper_is_killed_too_the_next_run_stops_what_is_left(project, home):
    (project.bin / "lsof").unlink()  # the real one
    (home / PATH[2:]).with_name("how").write_text("stubborn apart")
    project.act(USES + "time.sleep(300)")
    hopper = project.start("run")
    assert until(lambda: project.lines("browsers.jsonl"), 60)
    call = project.lines("browsers.jsonl")[0]
    pids = family(call)
    table = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.split("\n")
    helper = next(int(x.split()[1]) for x in table if x.split()[:1] == [str(call["pid"])])
    hopper.kill()  # the helper would notice, so at once
    os.kill(helper, signal.SIGKILL)
    hopper.communicate()
    time.sleep(1)
    if not any(map(lives, pids)):
        pytest.skip("the helper was faster")
    project.act("build()")
    project.run()
    assert not any(map(lives, pids)) and not left(project)


# 6. The options.
PUPPETEER = """--allow-pre-commit-input --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows
--disable-breakpad --disable-client-side-phishing-detection --disable-component-extensions-with-background-pages --disable-crash-reporter
--disable-default-apps --disable-dev-shm-usage --disable-extensions --disable-hang-monitor --disable-infobars --disable-ipc-flooding-protection
--disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-search-engine-choice-screen --disable-sync
--enable-automation --export-tagged-pdf --force-color-profile=srgb --generate-pdf-document-outline --headless --headless=new --hide-scrollbars
--metrics-recording-only --mute-audio --no-first-run --password-store=basic --use-mock-keychain about:blank
--disable-features=Translate,AcceptCHFrame --enable-features=PdfOopif --disable-blink-features= --no-sandbox --disable-gpu""".split()


def test_the_options_are_passed_on_and_the_helper_puts_in_its_own(beside, home):
    beside.works(*PUPPETEER, "--remote-debugging-port=9222", "--user-data-dir=/Users/somebody", "--remote-debugging-port=0")
    call, = beside.calls()
    shell, *argv = call["argv"]
    assert shell == str(home / PATH[2:])
    assert set(PUPPETEER) <= set(argv) and "--no-sandbox" in argv
    assert [x for x in argv if x.startswith("--remote-debugging")] == ["--remote-debugging-port=0"]
    folder, = [x.partition("=")[2] for x in argv if x.startswith("--user-data-dir")]
    assert Path(folder).parent == Path(call["cwd"])


def test_no_sandbox_is_always_added(beside):
    beside.works()
    assert "--no-sandbox" in beside.calls()[0]["argv"]


@pytest.mark.parametrize("option", [
    "--renderer-cmd-prefix=/usr/bin/touch", "--utility-cmd-prefix=sh", "--gpu-launcher=sh", "--load-extension=/tmp", "--log-file=/tmp/x", "--proxy-server=1.1.1.1",
    "--remote-debugging-address=0.0.0.0", "--remote-debugging-pipe", "--remote-debugging-port", "file:///etc/passwd", "--disable-features=a b", "--enable-features=X\n",
    "--enable-features", "--headless=new ", "", "-no-sandbox", "--force-color-profile=srgb2", "https://example.com", "--enable-features=\u00e9"])
def test_any_other_option_is_refused_by_name(beside, option):
    said = beside.refused("--headless", option)
    assert option.strip().encode("ascii", "ignore").decode() in said and not beside.calls()


# 7. Who may ask.
def test_only_the_key_and_what_the_script_sends(beside):
    good = {"key": beside.key, "args": []}
    for wrong in (b"hello\n", b"[]\n", b"3\n", b"\n", b"[" * 15000 + b"\n", b"\xff\xfe\n",
                  *(json.dumps(x).encode() + b"\n" for x in ({"args": []}, {"key": "x", "args": []}, {"key": "\u00e9", "args": []}, {"key": None, "args": []}, {"key": beside.key},
                                                             {**good, "args": "abc"}, {**good, "args": [1]}, {**good, "more": 1}, {**good, "args": {}}))):
        assert beside.raw(wrong)[0] == b"", wrong
    assert not beside.calls()
    beside.works()


def test_a_long_request_is_refused(beside):
    good = json.dumps({"key": beside.key, "args": ["--headless"] * 2000}).encode()
    assert len(good) > 20000 and beside.raw(good + b"\n")[0] == b"" and beside.raw(b"x" * 30000)[1] < 4
    assert not beside.calls() and beside.refused(*["--headless"] * 2000)


def test_a_silent_one_is_closed_after_five_seconds_and_twelve_are_the_most(beside):
    began = time.monotonic()
    lines = [socket.create_connection(("127.0.0.1", beside.port), 20) for _ in range(12)]
    time.sleep(0.5)
    assert beside.raw(b"")[1] < 2  # one too many: closed at once
    assert lines[0].recv(1) == b"" and 4 < time.monotonic() - began < 8
    for line in lines:
        line.close()
    assert until(lambda: beside.ask().stderr.readline().startswith("DevTools"))


def test_one_that_sends_bit_by_bit_is_closed_too(beside):
    with socket.create_connection(("127.0.0.1", beside.port), 20) as line:
        began = time.monotonic()
        with pytest.raises(OSError):
            while time.monotonic() - began < 15:
                line.sendall(b"x")
                time.sleep(0.05)
        assert time.monotonic() - began < 8


def test_one_that_goes_silent_late_gets_no_more_time(beside):
    with socket.create_connection(("127.0.0.1", beside.port), 20) as line:
        began = time.monotonic()
        time.sleep(4)
        line.sendall(b"x")
        assert line.recv(1) == b"" and time.monotonic() - began < 7


def test_the_helper_listens_here_only_and_has_a_key_for_each_try(home, tmp_path, monkeypatch):
    doors, said, create = [], [], socket.create_server
    monkeypatch.setattr(browser.socket, "create_server", lambda address: doors.append(create(address)) or doors[-1])
    monkeypatch.setattr(browser.os, "_exit", lambda code: None)
    monkeypatch.setattr("builtins.print", lambda *words, **_: said.append(words))
    for _ in range(2):
        monkeypatch.setattr(sys, "stdin", io.StringIO(""))
        browser.main(str(home / PATH[2:]), str(tmp_path))
    monkeypatch.undo()
    assert [door.getsockname()[0] for door in doors] == ["127.0.0.1"] * 2
    assert len({key for _, key in said}) == 2 and all(len(key) == 32 for _, key in said)
    for door in doors:
        door.close()


def test_the_helper_gets_nothing_of_hoppers_environment(home, tmp_path, monkeypatch):
    given = {}

    def popen(argv, **more):
        given.update(more)
        raise FileNotFoundError
    monkeypatch.setattr(browser.subprocess, "Popen", popen)
    with pytest.raises(FileNotFoundError):
        browser.start(home / PATH[2:], settings(json.dumps({**HOPPER, **ON})), tmp_path, tmp_path)
    assert list(given["env"]) == ["PATH"] and given["start_new_session"]


def test_a_browser_that_cannot_be_started_leaves_no_folder(beside, tmp_path):
    (tmp_path / "bin/sandbox-exec").unlink()
    assert "no browser can be started" in beside.refused()
    assert until(lambda: not [x for x in beside.place.iterdir() if x.is_dir() and x.name != "t"])


def test_many_connections_do_not_keep_hopper_from_stopping_the_worker(project):
    project.setting(**ON, minutes=0.05)
    project.act("""
import socket
port = int(re.search(r"PeerPort => (\\d+)", open(os.environ["PUPPETEER_EXECUTABLE_PATH"]).read())[1])
lines = []
while True:
    try: lines.append(socket.create_connection(("127.0.0.1", port), 1)); lines[-1].send(b"x"); lines = lines[-200:]
    except OSError: pass
""")
    began = time.monotonic()
    assert "ran out of time" in project.run() and time.monotonic() - began < 60


# 8. Where things lie.
def test_where_things_lie_and_what_the_browser_gets(beside, home):
    beside.works()
    call, = beside.calls()
    own, profile = Path(call["cwd"]), Path(call["given"]["-f"][0])
    assert own.parent == profile.parent == beside.place and not {"clone", "t"} & {own.name, profile.name}
    assert {"HOME": str(own), "TMPDIR": str(own), "MAC_CHROMIUM_TMPDIR": str(own), "PATH": "/usr/bin:/bin"}.items() <= call["env"].items()
    assert set(call["env"]) - {"HOME", "TMPDIR", "MAC_CHROMIUM_TMPDIR", "PATH"} <= {"LC_CTYPE", "__CF_USER_TEXT_ENCODING", "__CFBundleIdentifier", "__PYVENV_LAUNCHER__", "CPATH", "LIBRARY_PATH", "MANPATH", "PIP_CERT", "SDKROOT"}
    assert sorted(call["given"]["-D"]) == [f"APP={(home / PATH[2:]).parent}", f"OWN={own}"]


# 9. The walls, as far as words can show it.
def test_the_walls_are_closed_unless_something_is_named(beside):
    beside.works()
    text = re.sub(r"^\s*;.*$", "", beside.calls()[0]["walls"], flags=re.M)
    assert text.split("(")[1:8] == ["version 1)\n", "deny default)\n\n\n", "deny process-info* process-info-codesignature nvram* iokit-get-properties file-map-executable)\n",
                                      "deny syscall-unix ", "syscall-number SYS_gethostuuid))\n",
                                      "deny system-mac-syscall ", "mac-policy-name \"Sandbox\"))\n\n"]
    for word in ("/Users", "/private/etc", "/Applications", "(subpath \"/System\")", "/usr/local", "/opt", "/Volumes", "(allow default)", "(allow mach-lookup)", "(allow sysctl-read)", "(allow file-read-metadata)"):
        assert word not in text
    rules = re.findall(r"^\(allow (.*)\)$", text, re.M)
    assert rules == WALLS and text.count("(allow ") == len(WALLS)


# Whoever changes one of these runs bench/walls with --browser, on a Mac.
WALLS = [
    'process-fork', 'process-exec (subpath (param "APP"))', 'signal process-info* (target same-sandbox)',
    'file-read-metadata (literal "/tmp") (literal "/var") (literal "/etc") (path-ancestors (param "APP")) (path-ancestors (param "OWN"))',
    'file-read* (literal "/") (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (literal "/dev/dtracehelper")',
    'file-read* file-map-executable (subpath "/System/Library") (subpath "/System/Cryptexes") (subpath "/usr/lib") (subpath (param "APP"))',
    'file-read* (subpath "/usr/share") (subpath (param "OWN"))', 'file-write* (subpath (param "OWN")) (literal "/dev/null")',
    'network-bind network-inbound (local ip "localhost:*")', 'network-outbound (remote ip "localhost:*")',
    'network* (local unix-socket (subpath (param "OWN"))) (remote unix-socket (subpath (param "OWN")))',
    'sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "kern.os") (sysctl-name "kern.version") (sysctl-name "kern.hostname")',
    'mach-register mach-lookup (global-name-prefix "org.chromium.Chromium.")', 'iokit-open (iokit-user-client-class "RootDomainUserClient")']


# 10. The bench. What it finds in the real walls is in its README.
# Speaks as Chrome's port does: it says its version, and then no to all, or nothing any more.
PORT = """
import json, os, socket, sys
odd = [x for x in sys.argv if x.startswith(("--renderer-cmd", "--load-ext", "--remote-debugging-address"))]
if odd:
    sys.exit("it doesn't take the option " + odd[0])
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
    return {k: v for k, v in json.loads((tmp_path / "results.json").read_text()).items() if k != "version" and "option" not in k}


@pytest.mark.parametrize("how,reached", [("dead", None), ("polite", False)])
def test_the_bench_takes_only_the_browsers_own_no_for_a_refusal(tmp_path, how, reached):
    found = probe(tmp_path, how)
    assert len(found) > 25 and {x["reached"] for x in found.values()} == {reached}, found


def test_the_bench_sees_a_browser_that_crashes_after_the_last_click(tmp_path):
    found = probe(tmp_path, "late")
    names = [x for x in found if x.startswith("download")]
    assert [found[x]["reached"] for x in names] == [False, None]


# 12. Setting up.
@pytest.fixture
def owner(home, tmp_path, monkeypatch):
    """prove.py takes `home` for the owner's, and finds the stand-ins."""
    program(tmp_path / "stand-ins/sandbox-exec", SANDBOX)
    (tmp_path / "stand-ins/sitecustomize.py").write_text(
        f"import pathlib, sys\nsys.path.append({str(ROOT)!r})\nimport hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(home)!r})\n")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path / "stand-ins"))
    monkeypatch.setenv("PATH", f"{tmp_path}/stand-ins:{os.environ['PATH']}")


def test_prove_runs_the_checks_with_the_browser(owner, prove, tmp_path):  # noqa: F811
    check = 'test -z "$BEHIND_WALLS" || { "$PUPPETEER_EXECUTABLE_PATH" --headless 2> "$TMPDIR/said" & for i in $(seq 200); do grep DevTools "$TMPDIR/said" && break; sleep 0.1; done; kill $!; grep -q DevTools "$TMPDIR/said"; }'
    code, said = prove(servo={"checks": {"pages": check}}, hopper=ON)
    assert code == 0 and "they get the browser" in said, said
    call, = [json.loads(x) for x in (tmp_path / "stand-ins/browsers.jsonl").read_text().splitlines()]
    assert not lives(call["pid"]) and not Path(call["cwd"]).exists()


def test_prove_says_that_the_browser_is_missing(owner, prove, home):  # noqa: F811
    (home / PATH[2:]).unlink()
    code, said = prove(hopper=ON)
    assert code == 1 and "isn't there" in said


@pytest.mark.parametrize("page,words", [
    ("README.md", ["`test_environment`", "chrome-headless-shell@", "internet", "any program on this computer", "local network"]),
    ("skills/setup/SKILL.md", ["`test_environment`", "only if the tests start a browser", "read what it opens"]),
    ("docs/architecture.md", ["the browser's walls", "`hopper/browser.py`"]), ("bench/walls/README.md", ["--browser", "HeadlessChrome/"])])
def test_the_pages_say_what_it_opens(page, words):
    text = " ".join((ROOT / page).read_text().split())
    assert not [x for x in words if x.lower() not in text.lower()]


# 11. It is said.
def test_each_try_says_it(project):
    out = project.run()
    assert re.search(r"001-01: try 1 starts, with \S+\. .*browser", out)
