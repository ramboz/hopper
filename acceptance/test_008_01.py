"""Slice 008-01: tests that need a browser. `sandbox-exec` and the browser are stand-ins here: only bench/walls, on a Mac, tries the browser's real walls."""

import json
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import stand_ins

pytestmark = pytest.mark.skipif(stand_ins.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")
ROOT = Path(__file__).resolve().parent.parent
PATH = "~/browsers/chrome-headless-shell-test/chrome-headless-shell"
NAME = "PUPPETEER_EXECUTABLE_PATH"
SAID = "DevTools listening on ws://127.0.0.1:4242/devtools/browser/abc"


def browser(path=PATH, **more):
    return {"local_servers": True, "test_environment": {"browser": {"path": path, **more}}}


# Notes how it was called, and starts the program in its own place, as the real one does.
SANDBOX = '''
import json, os, pathlib, sys
args, given = sys.argv[1:], {}
while args[0].startswith("-"):
    given.setdefault(args[0], []).append(args[1])
    args = args[2:]
with open(pathlib.Path(__file__).resolve().parent / "browsers.jsonl", "a") as f:
    f.write(json.dumps({"walls": given["-f"][0], "argv": args, "env": sorted(os.environ), "cwd": os.getcwd(), "pid": os.getpid()}) + "\\n")
os.execv(args[0], args)
'''
# Says what Chrome says, and has a child that doesn't care about a polite signal.
CHROME = f'''
import pathlib, subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(300)"])
pathlib.Path("child").write_text(str(child.pid))
print("some noise\\n\\n{SAID}", file=sys.stderr, flush=True)
time.sleep(300)
'''
# In the worker: `opened()` starts the script as a test would, and `told` is what the test gets.
WORKER = f'''
told, scripts = {{}}, []
def opened(*options):
    scripts.append(subprocess.Popen([os.environ["{NAME}"], *options], stderr=subprocess.PIPE, text=True, start_new_session=True))
    last = ""
    for line in scripts[-1].stderr:  # Puppeteer reads on too, and Perl may complain about the language first
        last = line.strip() or last
        if last.startswith("DevTools"):
            break
    return last
def calls():
    return [json.loads(x) for x in open("BIN/browsers.jsonl")]
def lives(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE, text=True).stdout.strip()[:1] not in ("", "Z")
def until(what):
    end = time.time() + 5
    while not what() and time.time() < end:
        time.sleep(0.05)
    return bool(what())
'''


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{text}")
    path.chmod(0o755)


def lives(pid):
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE, text=True).stdout.strip()[:1] not in ("", "Z")


def until(what, seconds=5):
    end = time.monotonic() + seconds
    while not what() and time.monotonic() < end:
        time.sleep(0.05)
    return bool(what())


@pytest.fixture
def project(ready, tmp_path, monkeypatch):
    """A project whose hopper.json asks for the browser, and a hopper that takes tmp_path/home for the owner's."""
    ready.home = (tmp_path / "home").resolve()
    program(ready.home / PATH[2:], CHROME)
    program(ready.bin / "sandbox-exec", SANDBOX)
    home = f"import pathlib, hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(ready.home)!r})\n"
    monkeypatch.setattr(stand_ins, "QUICK", home + stand_ins.QUICK)
    ready.setting(**browser())
    return ready


def worker(project, code):
    """Run hopper with a worker that does this. Returns what it told, and the browsers that were started."""
    seen = project.bin / "seen.json"
    project.act(WORKER.replace("BIN", str(project.bin)) + code + f"\nopen({str(seen)!r}, 'w').write(json.dumps(told))\nbuild()")
    project.said = project.run()
    return json.loads(seen.read_text()), project.lines("browsers.jsonl")


def nothing_left(project):
    calls = project.lines("browsers.jsonl")
    return bool(calls) and not [x for x in calls if lives(x["pid"]) or Path(x["cwd"]).exists() or Path(x["walls"]).exists()]


# 1. The setting.
@pytest.mark.parametrize("setting,name", [
    ({"local_servers": True, "test_environment": {"android": {}}}, "android"), ({**browser(), "local_servers": False}, "local_servers"),
    (browser("~/bin/chrome-headless-shell"), "browser.path"), (browser("~/chrome-headless-shell-1/chrome"), "browser.path"),
    (browser(env="chrome"), "browser.env"), (browser(env="PATH"), "browser.env"), (browser(env="HOME"), "browser.env")])
def test_a_wrong_setting_is_refused_by_name(project, setting, name):
    project.setting(**setting)
    assert name in project.run(code=2) and not project.claims and not project.lines()


@pytest.mark.parametrize("more", [{}, {"test_environment": {}}])
def test_without_it_nothing_more_is_started(project, more):
    project.setting(local_servers=True, **more)
    told, calls = worker(project, "told['beside'] = sorted(os.listdir('..'))")
    assert told == {"beside": ["clone", "t"]} and not calls
    assert NAME not in project.lines()[0]["env"] and "browser" not in project.said


# 2. What this computer lacks.
@pytest.mark.parametrize("change,words", [(lambda path: path.unlink(), "isn't there"), (lambda path: path.chmod(0o644), "can't be run")])
def test_a_missing_browser_is_said_before_anything_is_claimed(project, change, words):
    change(project.home / PATH[2:])
    found = json.loads(project.run("status", "--json"))
    assert found["next"] == "001-01" and words in " ".join(found["missing"])
    assert words in project.run(code=2) and not project.claims and not project.lines()


# 3., 8. and 11. From inside.
def test_six_browsers_each_with_a_folder_of_its_own(project):
    told, calls = worker(project, "told['said'] = [opened('--headless', 'about:blank') for _ in range(7)]; told['clone'] = os.getcwd()")
    assert told["said"][:6] == [SAID] * 6 and told["said"][6] and "DevTools" not in told["said"][6]
    folders, walls = {Path(x["cwd"]).resolve() for x in calls}, {Path(x["walls"]).resolve() for x in calls}
    assert len(folders) == 6 and {x.parent for x in folders | walls} == {Path(told["clone"]).resolve().parent}
    for call in calls:
        assert {"HOME", "TMPDIR", "MAC_CHROMIUM_TMPDIR", "PATH"} <= set(call["env"]) and not {NAME, "ANTHROPIC_BASE_URL"} & set(call["env"])
    assert re.search(r"001-01: try 1 starts, .*browser", project.said) and nothing_left(project)


# 4. The end of a browser.
def test_when_the_script_is_killed_its_browser_goes(project):
    told, _ = worker(project, """
opened()
call = calls()[0]
pids = [call["pid"], int(open(call["cwd"] + "/child").read())]
told["before"] = all(map(lives, pids))
scripts[0].kill()
told["after"] = until(lambda: not any(map(lives, pids)) and not os.path.exists(call["cwd"]))
""")
    assert told == {"before": True, "after": True}


def test_when_the_browser_ends_the_script_ends_too(project):
    told, _ = worker(project, "opened(); os.kill(calls()[0]['pid'], 9); told['ended'] = until(lambda: scripts[0].poll() is not None)")
    assert told["ended"]


# 5. The end of a try.
def test_nothing_is_left_at_the_time_limit(project):
    project.setting(**browser(), minutes=0.05)
    project.act(WORKER + "opened(); time.sleep(300)")
    assert "ran out of time" in project.run() and nothing_left(project)


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGKILL])
def test_nothing_is_left_when_hopper_is_stopped_or_killed(project, number):
    project.act(WORKER + "opened(); time.sleep(300)")
    hopper = project.start("run")
    assert until(lambda: project.lines("browsers.jsonl"), 60)
    hopper.send_signal(number)
    hopper.communicate(timeout=60)
    first, = project.lines("browsers.jsonl")
    assert until(lambda: not lives(first["pid"]))
    project.act("build()")
    project.run()  # after a SIGKILL, this one clears the rest
    assert nothing_left(project)


# 6. The options.
def test_the_helper_chooses_port_folder_and_program(project):
    _, calls = worker(project, "opened('--headless=new', '--disable-features=A,B', '--remote-debugging-port=9222', '--user-data-dir=/Users/somebody')")
    (shell, *argv), own = calls[0]["argv"], calls[0]["cwd"]
    assert shell == str(project.home / PATH[2:]) and {"--headless=new", "--disable-features=A,B", "--no-sandbox"} <= set(argv)
    assert [x for x in argv if "remote-debugging" in x] == ["--remote-debugging-port=0"]
    folder, = [x.partition("=")[2] for x in argv if "user-data-dir" in x]
    assert Path(own).resolve() in Path(folder).resolve().parents


def test_any_other_option_is_refused_by_name(project):
    odd = ["--renderer-cmd-prefix=/usr/bin/touch", "--load-extension=/tmp", "--remote-debugging-address=0.0.0.0", "--remote-debugging-pipe", "https://example.com"]
    told, calls = worker(project, f"told['said'] = [[opened('--headless', x), scripts[-1].wait(20)] for x in {odd!r}]")
    assert len(told["said"]) == len(odd) and all(x in said and code == 1 for x, (said, code) in zip(odd, told["said"])) and not calls


# 9. The walls, as far as words can show it.
def test_the_walls_are_closed_unless_something_is_named(project):
    told, _ = worker(project, "opened(); told['walls'] = open(calls()[0]['walls']).read()")
    rules = re.sub(r"^\s*;.*$", "", told["walls"], flags=re.M)
    assert "(deny default)" in rules and "(allow default)" not in rules
    for word in ("/Users", "/private/etc", "/Applications", '(subpath "/System")', "/usr/local", "/opt", "/Volumes", "(allow mach-lookup)", "(allow network*)"):
        assert word not in rules


# 10. and 12. The pages.
@pytest.mark.parametrize("page,words", [
    ("README.md", ["test_environment", "chrome-headless-shell@", "internet"]), ("skills/setup/SKILL.md", ["test_environment", "browser"]),
    ("docs/architecture.md", ["browser's walls"]), ("bench/walls/README.md", ["--browser", "HeadlessChrome/"])])
def test_the_pages_have_it(page, words):
    text = (ROOT / page).read_text()
    assert not [x for x in words if x not in text]
