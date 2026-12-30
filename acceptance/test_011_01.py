"""Slice 011-01: a command of the project beside the worker. `sandbox-exec` is a stand-in here, apart from one test that a Mac runs with the real one.
What these can't show: every way out of the walls (bench/walls --command, criterion 8), and a real project (criterion 11)."""

import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import stand_ins

pytestmark = pytest.mark.skipif(stand_ins.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")
ROOT = Path(__file__).resolve().parent.parent
COMMAND, NAME, VALUE = "scripts/test-environment.sh", "SHOP_ADDRESS", "ws://127.0.0.1:4242/a?b=c"
ON = {"local_servers": True, "tools": ["~/node"], "test_environment": {"command": COMMAND, "env": [NAME]}}
# What macOS, and Apple's own Python, add to an environment by themselves.
ADDED = {"LC_CTYPE", "__CF_USER_TEXT_ENCODING", "__CFBundleIdentifier", "__PYVENV_LAUNCHER__", "CPATH", "LIBRARY_PATH", "MANPATH", "PIP_CERT", "SDKROOT"}

# Notes how it was called, and starts the program in its own place, as the real one does.
SANDBOX = '''
import json, os, pathlib, sys
args, given = sys.argv[1:], {}
while args[0].startswith("-"):
    given.setdefault(args[0], []).append(args[1])
    args = args[2:]
walls = pathlib.Path(given["-f"][0]).resolve()
with open(pathlib.Path(__file__).resolve().parent / "sandbox.jsonl", "a") as f:
    f.write(json.dumps({"walls": str(walls), "text": walls.read_text(), "env": dict(os.environ), "cwd": os.getcwd(), "pid": os.getpid(), "parent": os.getppid()}) + "\\n")
os.execvp(args[0], args)
'''
# The project's script. It notes what it finds, and has a child that doesn't care about a polite signal.
SCRIPT = f'''#!{sys.executable}
import json, os, pathlib, signal, socket, subprocess, sys, time
def say(*lines):
    print(*lines, sep="\\n", flush=True)
def child(before=""):
    code = before + "import os, signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print(os.getpid(), flush=True); time.sleep(300)"
    return int(subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout.readline())
door = socket.create_server(("127.0.0.1", int(os.environ["PORT"])))  # it is free
found = {{"files": sorted(os.listdir()), "args": sys.argv[1:], "pids": [os.getpid(), child()]}}
def note():
    with open("BIN/commands.jsonl", "a") as f:
        f.write(json.dumps(found) + "\\n")
'''
READY = f"note(); say('{NAME}={VALUE}', 'ready')\n"
STAYS = "time.sleep(300)\n"
# Two more children: one that left the group, and one that has nothing in common with the command but its folder.
APART = "import os; os.fork() and os._exit(0); os.setsid(); os.fork() and os._exit(0)\n"
LOOSE = f"os.chdir(os.environ['HOME'])\nfound['pids'] += [child('import os; os.setsid()\\n'), child({APART!r})]\n"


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


@pytest.fixture
def project(ready, tmp_path, monkeypatch):
    """A project whose hopper.json names a command, and a hopper that takes tmp_path/home for the owner's. `script` puts another one on main."""
    ready.home = (tmp_path / "home").resolve()
    program(ready.home / "node/bin/hello", "#!/bin/bash\necho hello\n")
    program(ready.bin / "sandbox-exec", f"#!{sys.executable}\n{SANDBOX}")
    home = f"import pathlib, hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(ready.home)!r})\n"
    monkeypatch.setattr(stand_ins, "QUICK", home + stand_ins.QUICK)

    def script(code, whole=False):
        text = code if whole else SCRIPT.replace("BIN", str(ready.bin)) + code
        program(ready.seed / COMMAND, text)
        ready.plan({COMMAND: text})
    ready.script = script
    script(READY + STAYS)
    ready.setting(**ON)
    return ready


def folders(project):
    """For each command that was started: the copy of main, its own folder, and the file with its walls."""
    return [[Path(p).resolve() for p in (x["cwd"], x["env"]["HOME"], x["walls"])] for x in project.lines("sandbox.jsonl")]


def left(project):
    """What is there of the commands: their processes, and their folders."""
    noted = project.lines("commands.jsonl")
    assert noted
    return [pid for x in noted for pid in x["pids"] if lives(pid)] + [str(path) for three in folders(project) for path in three if path.exists()]


def on_github(project):
    pull, = project.github["pulls"]
    return "\n".join([pull["body"], *pull["comments"]])


def real_lsof(project):
    if not shutil.which("lsof"):
        pytest.skip("what has cut all ties is found with it")
    (project.bin / "lsof").unlink()


def kept_waiting(project):
    """Start hopper with a worker that doesn't end, and wait until that one runs."""
    project.act(f"open({str(project.bin / 'began')!r}, 'w'); time.sleep(300)")
    hopper = project.start("run")
    assert until((project.bin / "began").exists, 60) and until(lambda: project.lines("commands.jsonl"))
    assert all(lives(pid) for pid in project.lines("commands.jsonl")[0]["pids"])
    return hopper


# 1. The setting.
def named(*names):
    return {"test_environment": {"command": COMMAND, "env": list(names)}}


@pytest.mark.parametrize("more,name", [
    ({"test_environment": {"command": ""}}, "test_environment.command"), ({"test_environment": {"command": " "}}, "test_environment.command"),
    ({"test_environment": {"command": [COMMAND]}}, "test_environment.command"), ({"local_servers": False}, "local_servers"),
    ({"test_environment": {"command": COMMAND, "browser": {"path": "~/node/chrome-headless-shell-1/chrome-headless-shell"}}}, "browser"),
    ({"test_environment": {"command": COMMAND, "env": NAME}}, "test_environment.env"), (named(1), "test_environment.env"),
    *((named(NAME, x), "test_environment.env") for x in (
        "shop_address", "SHOP-ADDRESS", "", "PATH", "HOME", "TMPDIR", "SHELL", "ANTHROPIC_BASE_URL", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_TMPDIR", "NODE_OPTIONS",
        "BUN_INSTALL", "PYTHONPATH", "PYTHONSTARTUP", "DYLD_INSERT_LIBRARIES", "GIT_DIR", "BASH_ENV", "ENV", "HTTPS_PROXY", "NO_PROXY"))])
def test_a_wrong_setting_is_refused_by_name(project, more, name):
    project.setting(**{**ON, **more})
    said = project.run(code=2)
    assert "hopper.json on main: " in said and name in said and "is not a setting" not in said and not project.claims and not project.lines()


def test_other_names_are_taken(project):
    names = ["PW_TEST_CONNECT_WS_ENDPOINT", "DATABASE_URL", "ENVIRONMENT", "MY_NODE_1", "PROXY_PORT"]
    project.script("note(); say(*(f'{x}=1' for x in " + repr(names) + "), 'ready')\n" + STAYS)
    project.setting(**{**ON, **named(*names)})
    project.run()
    assert {x: project.lines()[0]["env"].get(x) for x in names} == dict.fromkeys(names, "1")


@pytest.mark.parametrize("more", [{}, {"test_environment": {}}])
def test_without_it_nothing_more_is_started(project, more):
    seen = project.bin / "beside"
    project.act(f"open({str(seen)!r}, 'w').write(' '.join(sorted(os.listdir('..')))); build()")
    project.setting(local_servers=True, **more)
    said = project.run()
    assert seen.read_text() == "clone t" and not project.lines("sandbox.jsonl") and COMMAND not in said + on_github(project)


# 2. What runs is main's.
def test_it_runs_in_a_copy_of_main_that_was_set_up(project):
    project.setting(**{**ON, "test_environment": {"command": f"{COMMAND} --size 'a b' $HOME", "env": [NAME]}}, setup="echo x > installed")
    project.run()
    call, = project.lines("commands.jsonl")
    assert call["args"] == ["--size", "a b", "$HOME"]  # split as a shell does it, but no shell runs it
    assert {"installed", "hopper.json", "scripts", "acceptance"} <= set(call["files"])
    assert folders(project)[0][0] != Path(project.lines()[0]["cwd"]).resolve()


def test_the_worker_can_neither_read_nor_change_what_belongs_to_it(project):
    project.run()
    argv = project.lines()[0]["argv"]
    files = json.loads(argv[argv.index("--settings") + 1])["sandbox"]["filesystem"]
    closed, *opened = ([Path(x).resolve() for x in files.get(k, [])] for k in ("denyRead", "allowRead", "allowWrite"))
    three, = folders(project)
    for path in three:
        assert set(closed) & {path, *path.parents}
        assert not [x for some in opened for x in some if x in (path, *path.parents) or path in x.parents]
        assert Path(project.lines()[0]["cwd"]).resolve() not in (path, *path.parents)


def test_each_try_takes_the_script_that_is_on_main_then(project):
    """The first worker changes the script on its branch, and the owner changes it on main. The review refuses that try."""
    of_the_worker, of_the_owner = (SCRIPT.replace("BIN", str(project.bin)) + f"note(); say('{NAME}={who}', 'ready')\n{STAYS}" for who in ("worker", "owner"))
    project.act(f"""
if not os.path.exists("code.py"):
    write({COMMAND!r}, {of_the_worker!r})
    write({str(project.seed / COMMAND)!r}, {of_the_owner!r})
    for args in (["commit", "-qam", "mended"], ["push", "-q", "origin", "main"]):
        subprocess.run(["git", "-C", {str(project.seed)!r}, *args], check=True)
build()
""")
    project.servo("if 'review' in given and len((here / 'calls.jsonl').read_text().splitlines()) == 1:\n"
                  "    answer.update(verdict='fail', why='a blocker', blockers=['a blocker'])\n    code = 1")
    project.run()
    assert [x["env"][NAME] for x in project.lines()] == [VALUE, "owner"]
    assert "=worker" in stand_ins.git("show", f"hopper/001-01:{COMMAND}", cwd=project.bare)


# 3. What the command gets, and what the worker gets.
def test_what_the_command_gets(project):
    project.run(GH_TOKEN="of-the-owner", SHOP_LOGIN="of-the-owner")
    call, = project.lines("sandbox.jsonl")
    env, own = call["env"], Path(call["env"]["HOME"]).resolve()
    assert set(env) - ADDED == {"HOME", "TMPDIR", "PATH", "PORT"} and Path(env["TMPDIR"]).resolve() == own
    assert own not in (project.home, Path(call["cwd"]).resolve()) and project.home not in own.parents
    path = [Path(x).resolve() for x in env["PATH"].split(":")]
    assert project.home / "node/bin" in path and Path("/usr/bin").resolve() in path and Path("/bin").resolve() in path
    system = {Path(x).resolve() for x in ("/usr/bin", "/bin", "/usr/sbin", "/sbin")}
    assert not [x for x in path if x not in system and project.home / "node" not in x.parents]


def test_what_the_worker_gets(project):
    project.script(f"note(); say('a line', 'OTHER=1', 'PATH=/evil', ' ready', '{NAME}={VALUE}', 'ready', '{NAME}=late', 'LATE=1')\n{STAYS}")
    project.run()
    env = project.lines()[0]["env"]
    assert env[NAME] == VALUE and not {"OTHER", "LATE"} & set(env) and "/evil" not in env["PATH"]


# 4. If it doesn't get ready.
@pytest.mark.parametrize("code", [f"say('{NAME}=1')", f"say('ready', '{NAME}=1'); {STAYS}"])  # it ends, or a name is missing
def test_a_command_that_is_not_ready_costs_no_try(project, code):
    project.script(f"note(); print('some noise\\n\\nno such display', file=sys.stderr, flush=True); time.sleep(0.5); {code}\n")
    assert "no such display" in project.run(code=2)
    assert not project.lines() and left(project) == [] and not project.github["pulls"]
    assert not sum(x.get("cost") or 0 for x in project.events("end"))
    project.script(READY + STAYS)  # the owner mends it
    assert "001-01: try 1 starts" in project.run() and len(project.lines()) == 1


def test_it_has_sixty_seconds(project):
    project.script("note(); print('still looking', file=sys.stderr, flush=True)\nwhile True:\n    print('.', end='', flush=True); time.sleep(0.1)\n")
    began = time.monotonic()
    assert "still looking" in project.run(code=2)
    assert 55 < time.monotonic() - began < 100 and not project.lines() and left(project) == []


@pytest.mark.parametrize("change,words", [
    (lambda project: project.plan({COMMAND: None}), COMMAND), (lambda project: shutil.rmtree(project.home / "node"), "~/node"),
    (lambda project: (project.bin / "sandbox-exec").unlink(), "sandbox-exec")])
def test_what_is_missing_is_said_before_anything_is_claimed(project, change, words):
    change(project)
    if words == "sandbox-exec" and shutil.which(words):
        pytest.skip("a Mac has another one")
    found = json.loads(project.run("status", "--json"))
    assert found["next"] == "001-01" and words in " ".join(found["missing"])
    assert words in project.run(code=2) and not project.claims and not project.lines("sandbox.jsonl")


# 5. While the worker runs.
def test_what_it_prints_later_does_not_stop_it(project):
    done = project.bin / "printed"
    project.script(READY + f"""for stream in (sys.stdout, sys.stderr):
    print('x' * 5_000_000, file=stream, flush=True)
import stat
kept = [x.st_size for x in map(os.fstat, (1, 2)) if stat.S_ISREG(x.st_mode)]  # a file would grow and grow
pathlib.Path({str(done)!r}).write_text(str(max(kept, default=0)))
{STAYS}""")
    project.act(f"end = time.time() + 20\nwhile not os.path.exists({str(done)!r}) and time.time() < end:\n    time.sleep(0.1)\nbuild()")
    said = project.run()
    assert done.exists() and int(done.read_text()) < 1_000_000 and "waiting for the owner" in said and "xxxxx" not in said


def test_if_it_ends_the_worker_goes_on_and_it_is_said(project):
    said = project.run() + on_github(project)
    assert f"{COMMAND} has ended" not in said.replace("`", "")  # hopper's own words, only if it did
    project.plan({"001-02": stand_ins.a_slice(title="Another thing")})
    project.script(READY + "sys.exit(3)\n")
    project.act("time.sleep(3); build()")
    said = project.run().replace("`", "")
    pull = project.github["pulls"][-1]
    assert f"{COMMAND} has ended" in said and f"{COMMAND} has ended" in "\n".join([pull["body"], *pull["comments"]]).replace("`", "")
    assert len(project.lines()) == 2 and len(project.github["pulls"]) == 2


def test_the_time_limit_holds_whatever_it_prints(project):
    project.script(READY + "while True:\n    print('x' * 1000, flush=True)\n")
    project.setting(**ON, minutes=0.05)
    project.act("time.sleep(300)")
    assert "ran out of time" in project.run() and left(project) == []


# 6. The end.
def test_nothing_is_left_when_the_worker_ends(project):
    assert "waiting for the owner" in project.run() and left(project) == []


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGKILL])
def test_nothing_is_left_when_hopper_is_stopped_or_killed(project, number):
    real_lsof(project)
    project.script(LOOSE + READY + STAYS)
    hopper = kept_waiting(project)
    hopper.send_signal(number)
    hopper.communicate(timeout=60)
    until(lambda: not left(project))
    assert left(project) == []
    project.act("build()")
    project.run()  # after a SIGKILL, this one stops the worker


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGKILL])
def test_nothing_is_left_when_hopper_is_stopped_before_it_is_ready(project, number):
    project.script("note()\n" + STAYS)
    hopper = project.start("run")
    assert until(lambda: project.lines("commands.jsonl"), 60)
    hopper.send_signal(number)
    hopper.communicate(timeout=50)
    until(lambda: not left(project))
    assert left(project) == [] and not project.lines()


def test_what_outlives_the_command_goes_too(project):
    real_lsof(project)
    project.script(f"{LOOSE}{READY}time.sleep(2)\n")
    project.act("time.sleep(4); build()")
    project.run()
    assert left(project) == []


def test_if_both_are_killed_the_next_run_clears_up(project):
    real_lsof(project)
    hopper = kept_waiting(project)
    call, = project.lines("sandbox.jsonl")
    os.kill(hopper.pid, signal.SIGSTOP)  # so neither sees the other one end
    if call["parent"] != hopper.pid:
        os.kill(call["parent"], signal.SIGKILL)
    hopper.kill()
    hopper.communicate()
    project.act("build()")
    project.run()
    assert left(project) == []


# 7. The walls: as far as words can show it, and a few attempts with the real ones.
def test_the_walls_are_closed_unless_something_is_named(project):
    project.run()
    rules = re.sub(r"^\s*;.*$", "", project.lines("sandbox.jsonl")[0]["text"], flags=re.M)
    assert "(deny default)" in rules and "(deny system-mac-syscall" in rules and re.search(r"\(deny process-info\*[ )]", rules)  # "default" leaves these two open
    for word in ("(allow default)", '"/Users"', "/Applications", '"/Library', '(subpath "/System")', '(subpath "/private/etc")', '(subpath "/etc")', "/usr/local",
                 "/opt", "/Volumes", "mDNSResponder", "(allow mach-lookup)", "(allow network*)", "(allow sysctl-read)", "(allow file-read*)", "(allow process-exec)"):
        assert word not in rules


TRIES = """#!/bin/bash
through=""
try() { local name=$1; shift; "$@" > /dev/null 2>&1 && through="$through $name"; }
try own-folder /usr/bin/touch "$TMPDIR/x"
try copy /bin/cat hopper.json
try tool HOME_OF_OWNER/node/bin/hello
reach() { ! /usr/bin/nc -v -z -G 2 "$1" 9 2>&1 | /usr/bin/grep -q "not permitted"; }  # only a wall says that
try here reach 127.0.0.1
named() { /usr/bin/nc -v -z -G 2 localhost 9 2>&1 | /usr/bin/grep -q "refused"; }
try name named
try home /bin/cat HOME_OF_OWNER/secret
try clone /bin/ls "$HOME/../clone"
try write-copy /usr/bin/touch by-the-command
try write-outside /usr/bin/touch OUTSIDE/written
try program OUTSIDE/hello
try apps /bin/ls /Applications
try library /bin/ls /Library
try others /usr/bin/pgrep -f .
try away reach 192.0.2.1
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="the walls are macOS's")
def test_the_real_walls(project, tmp_path):
    (project.bin / "sandbox-exec").unlink()
    outside = tmp_path.resolve() / "outside"
    program(outside / "hello", "#!/bin/bash\necho hello\n")
    (project.home / "secret").write_text("of the owner")
    text = TRIES.replace("HOME_OF_OWNER", str(project.home)).replace("OUTSIDE", str(outside))
    project.script(f'{text}echo "{NAME}=$through"\necho "OWN_FOLDER=$HOME"\necho ready\nwhile :; do /bin/sleep 1; done\n', whole=True)
    project.setting(**{**ON, **named(NAME, "OWN_FOLDER")})
    alone, own = tmp_path / "alone", tmp_path / "alone/own"  # without walls each one gets through, or its failing would prove nothing
    (alone / "clone").mkdir(parents=True)
    own.mkdir()
    (alone / "hopper.json").write_text("{}")
    bare = subprocess.run(["/bin/bash", "-c", text + 'echo "$through"'], cwd=alone, env={"HOME": str(own), "TMPDIR": str(own), "PATH": "/usr/bin:/bin"}, stdout=subprocess.PIPE, text=True)
    assert bare.stdout.split() == re.findall(r"^try (\S+)", text, re.M)
    (outside / "written").unlink()
    project.run()
    worker, = project.lines()
    assert (Path(worker["env"]["OWN_FOLDER"]) / "../clone").resolve() == Path(worker["cwd"]).resolve()  # so the attempt on it was one
    assert worker["env"][NAME].split() == ["own-folder", "copy", "tool", "here", "name"] and not (outside / "written").exists()


# 9. It is said.
def test_each_try_and_each_pull_request_name_the_command(project):
    assert re.search(rf"001-01: try 1 starts, .*{re.escape(COMMAND)}", project.run()) and COMMAND in on_github(project)


# 10. Setting up.
def setup_tests():
    """The fixture `prove` of the project's own tests, which take their `conftest` from another folder."""
    ours = sys.modules.get("conftest")
    sys.modules["conftest"] = stand_ins
    try:
        about = importlib.util.spec_from_file_location("setup_tests", ROOT / "tests/test_setup.py")
        module = importlib.util.module_from_spec(about)
        about.loader.exec_module(module)
        return module
    finally:
        sys.modules.pop("conftest")
        if ours:
            sys.modules["conftest"] = ours


prove = setup_tests().prove


@pytest.fixture
def owner(tmp_path, monkeypatch):
    """prove.py takes tmp_path/home for the owner's, and finds the stand-in."""
    home, bin_ = (tmp_path / "home").resolve(), tmp_path / "stand-ins"
    program(home / "node/bin/hello", "#!/bin/bash\necho hello\n")
    program(bin_ / "sandbox-exec", f"#!{sys.executable}\n{SANDBOX}")
    (bin_ / "sitecustomize.py").write_text(
        f"import pathlib, sys\nsys.path.append({str(ROOT)!r})\nimport hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(home)!r})\n")
    monkeypatch.setenv("PYTHONPATH", str(bin_))
    monkeypatch.setenv("PATH", f"{bin_}:{os.environ['PATH']}")
    return bin_


def test_prove_runs_the_checks_with_the_command(owner, prove, tmp_path):
    bin_ = owner
    program(tmp_path / "project" / COMMAND, SCRIPT.replace("BIN", str(bin_)) + READY + STAYS)
    code, said = prove(servo={"checks": {"pages": f'test -z "$BEHIND_WALLS" || test "${NAME}" = "{VALUE}"'}}, hopper=ON)
    assert code == 0 and COMMAND in said, said
    call, = [json.loads(x) for x in (bin_ / "commands.jsonl").read_text().splitlines()]
    assert not [pid for pid in call["pids"] if lives(pid)]


def test_setup_brings_a_script_for_playwright(project):
    found = [x for x in (ROOT / "skills/setup").glob("*") if x.is_file() and x.suffix not in (".md", ".py") and "run-server" in x.read_text(errors="replace")]
    assert len(found) == 1
    copies = [found[0], *(ROOT / "hosts").glob(f"*/skills/setup/{found[0].name}")]
    assert len(copies) == 1 + len(list((ROOT / "hosts").glob("*/skills/setup"))) > 1 and all(os.access(x, os.X_OK) for x in copies)
    text = found[0].read_text()
    assert text.startswith("#!/bin/bash\n") and not [x for x in ("MAC_CHROMIUM_TMPDIR", "PLAYWRIGHT_BROWSERS_PATH", "PW_TEST_CONNECT_WS_ENDPOINT=", "ready") if x not in text]
    assert re.search(r"--host[ =]127\.0\.0\.1\b", text) and re.search(r"\$\{?PORT\b", text)
    assert "0.0.0.0" not in text and not subprocess.run(["/bin/bash", "-n", str(found[0])]).returncode


@pytest.mark.parametrize("page,words", [
    ("README.md", ["ready", "`PORT`", "`TMPDIR`", "local network", "any program on this computer", "Homebrew", "cuts all ties"]),
    ("docs/architecture.md", ["`PORT`", "local network", "any program on this computer", "Homebrew"]),
    ("skills/setup/SKILL.md", ["`command`", "Playwright", "`owner_files`", "read what it opens"]), ("bench/walls/README.md", ["--command"]), ("bench/walls/run.py", ["--command"])])
def test_the_pages_have_it(page, words):
    text = (ROOT / page).read_text()
    if page in ("README.md", "docs/architecture.md"):  # the browser has some of these words in a section of its own
        text = "".join(x for x in re.split(r"^(?=#+ )", text, flags=re.M) if "`command`" in x.partition("\n")[0])
    text = " ".join(text.split())
    assert not [x for x in words if x.lower() not in text.lower()]
