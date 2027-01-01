"""Slice 011-02: hopper's own browser goes, and a script for Puppeteer comes. The browser is a stand-in here, and Node is the real one.
What these can't show: a real browser behind real walls (criterion 1, and bench/walls --command)."""

import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

import pytest
import stand_ins

pytestmark = pytest.mark.skipif(stand_ins.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")
ROOT = Path(__file__).resolve().parent.parent
SCRIPT, PLACE, NAME = ROOT / "skills/setup/puppeteer.mjs", "scripts/test-browser.mjs", "PUPPETEER_EXECUTABLE_PATH"
OPTIONS = ["--headless=new", "--remote-debugging-port=0", "--user-data-dir=/closed/to/the/script", "--window-size=1,2", "about:blank"]
OLD = {"path": "~/node/chrome-headless-shell-1/chrome-headless-shell", "env": NAME}

# Notes how it was called, says what Chrome says, and stays. It has a child, as Chrome does, which ends with it.
CHROME = f'''#!{sys.executable}
import json, os, subprocess, sys
child = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE)
with open("NOTES", "a") as f:
    f.write(json.dumps({{"args": sys.argv[1:], "env": dict(os.environ), "pids": [os.getpid(), child.pid]}}) + "\\n")
print("a line of noise\\n\\nDevTools listening on ws://127.0.0.1:4242/devtools/browser/%d" % os.getpid(), file=sys.stderr, flush=True)
child.wait()
'''
# Passes a call on, as the tests' own copy of hopper may not start what isn't in `tools`.
SANDBOX = '''
import os, sys
args = sys.argv[1:]
while args[0].startswith("-"):
    args = args[2:]
os.execvp(args[0], args)
'''


def lives(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE, text=True).stdout.strip()[:1] not in ("", "Z")


def until(what, seconds=10.0):
    end = time.monotonic() + seconds
    while not what() and time.monotonic() < end:
        time.sleep(0.05)
    return bool(what())


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return path


def filled(browser):
    """The script as an owner puts it into a project: with the path of their browser, which stands in it once."""
    text, times = re.subn(r"/Users/you/[^'\"`\n]*", lambda _: str(browser), SCRIPT.read_text())
    assert times == 1
    return text


class Beside:
    """The script as hopper runs it, and what the tests of a project do with it. They run in the root of the project."""
    def __init__(self, folder):
        self.root, self.own, self.notes = folder / "project", folder / "own", folder / "notes.jsonl"
        self.chrome, self.asked = program(folder / "chrome", CHROME.replace("NOTES", str(self.notes))), []
        self.own.mkdir(parents=True)
        program(self.root / PLACE, filled(self.chrome))
        self.path = os.path.dirname(shutil.which("node")) + ":/usr/bin:/bin"

    def start(self):
        with socket.create_server(("127.0.0.1", 0)) as door:
            self.port = door.getsockname()[1]
        self.process = subprocess.Popen([f"./{PLACE}"], cwd=self.root, text=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        env={"HOME": str(self.own), "TMPDIR": str(self.own), "PATH": self.path, "PORT": str(self.port)})
        said = []
        for line in self.process.stdout:
            said.append(line.rstrip("\n"))
            if said[-1] == "ready":
                break
        self.said, self.names = said, dict(x.split("=", 1) for x in said[:-1])
        return self

    def ask(self, *options):
        """What Puppeteer does: it starts the program that the variable names."""
        one = subprocess.Popen([self.names[NAME], *(options or OPTIONS)], cwd=self.root, env={"PATH": self.path, **self.names},
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.asked.append(one)
        return one

    def address(self, one):
        """What Puppeteer reads, or None if it ends without."""
        for line in one.stderr:
            if found := re.match(r"DevTools listening on (ws://\S+)$", line):
                return found[1]

    def browsers(self):
        return [json.loads(x) for x in self.notes.read_text().splitlines()] if self.notes.exists() else []

    def left(self):
        """The processes of the browsers that still run, and the folders in the script's own."""
        return [pid for x in self.browsers() for pid in x["pids"] if lives(pid)] + sorted(x.name for x in self.own.iterdir())

    def works(self):
        one = self.ask()
        good = bool(self.address(one))
        one.kill()
        one.wait()
        return good and self.process.poll() is None

    def send(self, data, hard=False):
        with socket.create_connection(("127.0.0.1", self.port), 5) as line:
            line.sendall(data)
            time.sleep(0.1)
            if hard:  # as when the other end is killed
                line.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))

    def end(self):
        for one in [*self.asked, *([self.process] if hasattr(self, "process") else [])]:
            one.kill()
            one.wait()
        for pid in [pid for x in self.browsers() for pid in x["pids"] if lives(pid)]:  # hopper does this, and the script can't once it is killed
            with suppress(ProcessLookupError):  # a child ends by itself, with its browser
                os.kill(pid, signal.SIGKILL)


@pytest.fixture
def beside(tmp_path):
    assert shutil.which("node"), "these tests need Node"
    it = Beside(tmp_path)
    yield it
    it.end()


# 1. and 2. The script for Puppeteer.
def test_setup_brings_it_and_it_may_be_run():
    copies = [SCRIPT, *(ROOT / "hosts").glob("*/skills/setup/puppeteer.mjs"), *(ROOT / "hosts").glob("*/plugins/hopper/skills/setup/puppeteer.mjs")]
    folders = [x for x in (ROOT / "hosts").rglob("playwright.sh")]
    assert len(copies) == 1 + len(folders) > 1 and all(os.access(x, os.X_OK) for x in copies)
    assert len({x.read_bytes() for x in copies}) == 1


def test_it_tells_hopper_what_the_tests_need(beside):
    beside.start()
    assert beside.said[-1] == "ready" and all(re.fullmatch(r"[A-Z0-9_]+=.+", x) for x in beside.said[:-1])
    assert (beside.root / beside.names[NAME]).samefile(beside.root / PLACE)  # the tests may look whether it is there
    assert not os.path.isabs(beside.names[NAME])  # the script lies elsewhere than the project of the worker


def test_each_test_gets_a_browser_and_a_folder_of_its_own(beside):
    beside.start()
    addresses = [beside.address(beside.ask()) for _ in range(3)]
    assert all(addresses) and len(set(addresses)) == 3
    given = [[x for x in call["args"] if x.startswith("--user-data-dir=")] for call in beside.browsers()]
    folders = [Path(x.partition("=")[2]).resolve() for one in given for x in one]
    assert [len(x) for x in given] == [1, 1, 1] and len(set(folders)) == 3 and all(beside.own.resolve() in x.parents for x in folders)
    for call in beside.browsers():
        assert "--no-sandbox" in call["args"]  # without it, Chrome doesn't start in walls, and a test needn't know that
        assert [x for x in call["args"] if not x.startswith(("--user-data-dir=", "--no-sandbox"))] == [x for x in OPTIONS if not x.startswith("--user-data-dir=")]
        assert beside.own.resolve() in [Path(call["env"]["MAC_CHROMIUM_TMPDIR"]).resolve(), *Path(call["env"]["MAC_CHROMIUM_TMPDIR"]).resolve().parents]


def test_many_at_once(beside):
    """More than the six that hopper's own allowed, as a project with many test files opens more."""
    beside.start()
    asked = [beside.ask() for _ in range(12)]
    assert all(beside.address(x) for x in asked) and len(beside.browsers()) == 12


@pytest.mark.parametrize("number", [signal.SIGKILL, signal.SIGTERM])
def test_a_browser_ends_with_its_test(beside, number):
    beside.start()
    stays, goes = beside.ask(), beside.ask()
    assert beside.address(stays) and beside.address(goes)
    goes.send_signal(number)
    goes.wait()
    assert until(lambda: len(beside.left()) == 3), beside.left()  # the other one, its child and its folder
    assert stays.poll() is None and beside.works()


def test_if_the_browser_ends_the_test_hears_of_it(beside):
    beside.start()
    one = beside.ask()
    assert beside.address(one)
    os.kill(beside.browsers()[0]["pids"][0], signal.SIGKILL)
    one.wait(10)
    assert until(lambda: beside.left() == []) and beside.works()


@pytest.mark.parametrize("data", [b"null\n", b'"text"\n', b'{"a": 1}\n', b"[1, 2]\n", b"\n", b"[", b"", b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n", b"\xff\xfe\n"])
def test_no_request_ends_it(beside, data):
    beside.start()
    beside.send(data)
    assert beside.works() and until(lambda: beside.left() == [])


@pytest.mark.parametrize("data", [b"", b"[", b'["--headless"]\n'])
def test_no_line_that_is_cut_ends_it(beside, data):
    beside.start()
    for _ in range(3):
        beside.send(data, hard=True)
    assert beside.works() and until(lambda: beside.left() == [])


@pytest.mark.parametrize("change", [lambda path: path.unlink(), lambda path: path.chmod(0o644)])
def test_a_browser_that_is_not_there_is_said_before_a_worker_costs_money(beside, change):
    change(beside.chrome)
    beside.start()
    assert "ready" not in beside.said and beside.process.wait(10) != 0
    assert str(beside.chrome) in beside.process.stderr.read().strip().splitlines()[-1]  # hopper shows the last line


def test_without_the_other_side_it_ends_at_once(beside):
    beside.start().process.kill()
    beside.process.wait()
    one = beside.ask()
    assert beside.address(one) is None and one.wait(10) != 0


def test_it_listens_on_this_computer_only(beside):
    beside.start()
    with pytest.raises(OSError):  # without a host, Node listens on each address there is, and so on this one
        socket.create_connection(("::1", beside.port), 5).close()
    text = SCRIPT.read_text()
    assert text.startswith("#!/usr/bin/env node\n") and "127.0.0.1" in text and "0.0.0.0" not in text
    assert set(re.findall(r"from ['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)", text)) and not [
        x for pair in re.findall(r"from ['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)", text) for x in pair if x and not x.startswith("node:")]


def test_a_worker_of_hopper_gets_a_browser(ready, tmp_path, monkeypatch):
    """The whole way, with a stand-in for `sandbox-exec`: hopper starts the script, and the worker's test finds its browser."""
    home, notes, seen = (tmp_path / "home").resolve(), tmp_path / "notes.jsonl", tmp_path / "seen.json"
    program(home / "node/bin/node", f"#!/bin/bash\nexec {shutil.which('node')} \"$@\"\n")
    program(ready.bin / "sandbox-exec", f"#!{sys.executable}\n{SANDBOX}")
    chrome = program(home / "browsers/chrome-headless-shell", CHROME.replace("NOTES", str(notes)))
    monkeypatch.setattr(stand_ins, "QUICK", f"import pathlib, hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(home)!r})\n" + stand_ins.QUICK)
    program(ready.seed / PLACE, filled(chrome))
    ready.plan({PLACE: filled(chrome)})
    named = [x for x in re.findall(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b", (ROOT / "skills/setup/SKILL.md").read_text()) if x in SCRIPT.read_text()]
    ready.setting(local_servers=True, tools=["~/node", "~/browsers"], test_environment={"command": PLACE, "env": sorted(set(named))})
    ready.act(f"""
one = subprocess.Popen([os.environ[{NAME!r}], *{OPTIONS!r}], stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
said = next((x for x in one.stderr if x.startswith("DevTools")), "nothing")
open({str(seen)!r}, "w").write(said)
build()
""")
    said = ready.run()
    assert seen.read_text().startswith("DevTools listening on ws://") and f"`{PLACE}`" in said
    assert until(lambda: not [pid for x in notes.read_text().splitlines() for pid in json.loads(x)["pids"] if lives(pid)])


# 3. The old setting.
@pytest.mark.parametrize("more", [{"browser": OLD}, {"browser": {}}, {"browser": OLD, "command": PLACE}, {"browser": "chrome"}])
def test_the_old_setting_is_refused_with_what_to_do(ready, more):
    ready.setting(local_servers=True, test_environment=more)
    for said in (ready.run(code=2), ready.run("status", code=2)):
        line = next(x for x in said.splitlines() if "test_environment.browser" in x)
        assert "hopper.json on main: " in line and "`command`" in line and "skills/setup/puppeteer.mjs" in line and "is not a setting" not in line
    assert not ready.claims and not ready.lines()


# 4. It is gone.
def test_the_code_is_gone():
    assert not [x for x in ROOT.rglob("hopper/browser.py") if ".venv" not in x.parts] and not (ROOT / "tests/test_browser.py").exists()
    for folder in (ROOT / "hopper", ROOT / "skills/setup"):
        for path in folder.glob("*.py"):
            assert not re.search(r"\bimport\b.*\bbrowser\b|\bbrowser\.\w+\(|chrome-headless-shell", path.read_text()), path


def test_the_bench_keeps_only_the_command():
    said = subprocess.run([sys.executable, str(ROOT / "bench/walls/run.py"), "--help"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout
    assert "--command" in said and "--browser" not in said and "--browser " not in (ROOT / "bench/walls/README.md").read_text()


@pytest.mark.parametrize("page,gone", [
    ("README.md", ["### Tests that need a browser", "#tests-that-need-a-browser", '"browser":', "--browser"]),
    ("docs/architecture.md", ["### The browser's walls", "`hopper/browser.py`", "--browser"]),
    ("skills/setup/SKILL.md", ["#tests-that-need-a-browser", '"browser":'])])
def test_the_pages_do_not_name_it(page, gone):
    text = (ROOT / page).read_text()
    assert not [x for x in gone if x in text]


@pytest.mark.parametrize("page", ["README.md", "skills/setup/SKILL.md"])
def test_the_pages_have_the_script(page, tmp_path):
    text = " ".join((ROOT / page).read_text().split())
    assert "puppeteer.mjs" in text and "Puppeteer" in text and "headless shell" in text


# 5. The limit.
def test_the_limit_is_the_next_fifty():
    lines = [x for path in (ROOT / "hopper").rglob("*.py") for x in path.read_text().splitlines() if x.strip()]
    limit = -(-len(lines) // 50) * 50
    assert limit <= 1850  # ADR-0010
    for page, words in (("tests/test_all.py", f"<= {limit}\n"), ("docs/architecture.md", f"at most {limit} lines"), ("docs/product-vision.md", f"At most {limit} lines")):
        assert words in (ROOT / page).read_text(), page
