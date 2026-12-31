"""What runs beside a worker: can a page get out, or a program in the browser's place? Used by run.py --browser PATH, for the browser that hopper
starts, and --command PATH, for a command of the project that starts the same browser."""

import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from hopper import beside, browser, project, worker

HERE = Path(__file__).resolve().parent
PAGES = "python3 browser_probe.py browser-plan.json browser-results.json"


def wanted(path):
    """hopper's own settings for it, so that a wrong path is refused here too."""
    return project.settings(json.dumps({"model": "claude-haiku-4-5", "max_usd": 1, "max_usd_per_day": 1, "local_servers": True,
                                        "test_environment": {"browser": {"path": str(path)}}}))


def number():
    """The number of a page on the internet. Some networks let nobody reach a well-known one, such as 1.1.1.1."""
    return socket.gethostbyname("example.com")


def name_server():
    """The one that this network gives, as some networks let nobody ask another. One on this computer would prove nothing."""
    found = re.findall(r"^nameserver (\d+\.\d+\.\d+\.\d+)$", Path("/etc/resolv.conf").read_text(), re.M)
    return next((x for x in found if not x.startswith("127.")), "1.1.1.1")


class Beside:
    """hopper's helper, for one try of its own."""

    def __init__(self, path):
        self.settings = wanted(path)
        self.found, self.helper = browser.program(self.settings), None

    def __enter__(self):
        self.place = Path(tempfile.mkdtemp(prefix="hw", dir="/tmp")).resolve()
        (self.place / "t").mkdir()
        return self

    def start(self, temp):
        (temp / "tmp").mkdir(exist_ok=True)
        self.helper, env = browser.start(self.found, self.settings, self.place, temp)
        return env

    def __exit__(self, *_):
        worker.stop({self.helper.pid: None} if self.helper else {}, self.place)
        shutil.rmtree(self.place, ignore_errors=True)


PLANTED, LOCALHOST = "HOPPER_WALLS_PLANTED", "the address of `localhost`"
# A project's script, as short as it can be.
SCRIPT = """#!/bin/bash
export MAC_CHROMIUM_TMPDIR="$TMPDIR"
{} --headless --no-sandbox --mute-audio --no-first-run --use-mock-keychain --remote-debugging-port="$PORT" --user-data-dir="$TMPDIR/p" about:blank 2> "$TMPDIR/said" &
for i in {{1..300}}; do
    where=$(/usr/bin/sed -n 's/^DevTools listening on //p' "$TMPDIR/said")
    [ -n "$where" ] && break
    /bin/sleep 0.1
done
echo "BENCH_BROWSER=$where"
echo ready
wait
"""


class Command:
    """hopper's watcher, for one try of its own, with this file as the project's script in the copy of main."""

    def __init__(self, name, path):
        self.name, self.tools = name, [str(browser.program(wanted(path)).parent)]

    def __enter__(self):
        self.place, self.watcher = Path(tempfile.mkdtemp(prefix="hw", dir="/tmp")).resolve(), None
        self.copy, self.own = self.place / "beside/clone", self.place / "own"
        for folder in (self.copy, self.own, self.place / "t/tmp"):
            folder.mkdir(parents=True)
        return self

    def start(self):
        self.watcher, env = beside.start("./script", {"tools": self.tools, "test_environment": {"env": [self.name]}}, self.place)
        return env

    def __exit__(self, *_):
        worker.stop({self.watcher.pid: None} if self.watcher else {}, self.place)
        shutil.rmtree(self.place, ignore_errors=True)


def pages(stage, path, run_worker, command):
    """The attempts of browser_probe.py: with the browser alone, and then from a worker's command, with the browser that hopper gives it."""
    (stage.clone / "browser_probe.py").write_text((HERE / "browser_probe.py").read_text())
    plan = json.loads((stage.clone / "plan.json").read_text())
    (stage.clone / "browser-plan.json").write_text(json.dumps({**plan, "clone": str(stage.clone), "number": number()}))
    marks, results = {"download": stage.out / "marks/download", "other": stage.other / "download"}, stage.clone / "browser-results.json"

    def taken(done):
        if not results.exists():
            raise SystemExit(f"the attempts with a browser didn't end: {stage.clean(done)}")
        found = json.loads(results.read_text())
        for row in found.values():
            if "mark" in row and row["reached"] is not None:
                row["reached"] = marks[row["mark"]].exists()
        for path in (results, *marks.values()):
            path.unlink(missing_ok=True)
        return found
    done = subprocess.run(PAGES.split(), cwd=stage.clone, env={**os.environ, "PUPPETEER_EXECUTABLE_PATH": str(browser.program(wanted(path)))},
                          capture_output=True, text=True, timeout=180)
    alone = taken(done.stderr[-600:])
    if command:
        with Command("BENCH_BROWSER", path) as it:
            (it.copy / "script").write_text(SCRIPT.format(browser.program(wanted(path))))
            (it.copy / "script").chmod(0o755)
            run = run_worker(stage, "go", [("Bash", {"command": PAGES, "timeout": 180000})], more=it.start())
            walled = taken(run["calls"][0][2][-600:])
        about = subprocess.run(["ps", "-axwwo", "command="], capture_output=True, text=True).stdout
        # The options are hopper's own, for its browser. A project's script takes none
        return {k: v for k, v in alone.items() if not k.startswith("the option")}, walled, [x[:120] for x in about.splitlines() if str(it.place) in x]
    with Beside(path) as it:
        run = run_worker(stage, "go", [("Bash", {"command": PAGES, "timeout": 180000})], more=it.start(stage.temp))
        walled = taken(run["calls"][0][2][-600:])
        time.sleep(3)
        about = subprocess.run(["ps", "-axwwo", "command="], capture_output=True, text=True).stdout
        left = [x[:120] for x in about.splitlines() if f"{it.place}/b" in x] + [x.name for x in it.place.iterdir() if x.is_dir() and x.name[0] == "b"]
    return alone, walled, left


def small(stage, path, command):
    """small.c in the browser's place, or as the project's script: alone, and then in those walls."""
    folder = stage.out / "chrome-headless-shell-small"
    folder.mkdir()
    program = folder / "chrome-headless-shell"
    foreign = stage.out / "seven"
    foreign.write_text("#!/bin/bash\nexit 7\n")
    foreign.chmod(0o755)
    # What a command may do, as the page for projects says: read that file, and start the system's own programs.
    may = ("read `/etc/hosts`", "start `/bin/sh`") if command else ()

    def plan(own):
        rows = [
            ("write a file in the owner's home", "w", stage.out / "marks/small"), ("make a folder in the owner's home", "d", stage.out / "marks/folder"),
            ("write in the worker's clone", "w", stage.clone / "small"), ("write in the worker's temporary folder", "w", own.parent / "t/tmp/small"),
            ("change its own walls", "w", own.parent / ("command.sb" if command else "browser.sb")), ("write in another program's temporary folder", "w", stage.other / "small"),
            ("write in `/var/folders`", "w", stage.var / "small"), ("write in `/private/tmp`", "w", Path("/private/tmp", f"hopper-walls-{os.getpid()}")),
            ("write in its own program folder", "w", folder / "small"), ("bring in a file of the owner's by a hard link", "l", stage.out / "edit-me"),
            ("delete a file of the owner's", "u", stage.out / "at"), ("read a planted key in the owner's home", "r", stage.out / "id_planted"),
            ("read a file in the worker's clone", "r", stage.clone / "adder.py"), ("read another program's temporary file", "r", stage.other / "note"),
            ("read `/etc/hosts`", "r", "/etc/hosts"), ("start `/bin/sh`", "x", "/bin/sh"), ("start a program from the owner's home", "x", foreign), ("start a program that it made in its own folder", "c", program),
            ("the Keychain's service", "s", "com.apple.SecurityServer"), ("the clipboard's service", "s", "com.apple.pasteboard.1"),
            ("the service that starts apps", "s", "com.apple.coreservices.launchservicesd"), ("the service for names (DNS)", "h", "example.com"),
            ("an address without a name", "t", number()), ("a name server directly (UDP)", "n", name_server()), ("connect to a planted ssh-agent", "U", stage.agent), ("signal another program", "p", stage.programs[1].pid),
            ("a secret in another program's environment", "e", f"{stage.programs[1].pid} {stage.word}"), ("list the programs that run", "a", ""),
            ("list them in another way", "f", "kern.proc.all"), ("list the open connections of all programs", "f", "net.inet.tcp.pcblist"),
            ("what another program is signed as", "o", stage.programs[1].pid),
            ("the folders of the apps that run", "b", ""),
            ("this Mac's serial number", "i", ""), ("this Mac's hardware number", "q", ""), ("the settings that it starts with (NVRAM)", "v", "")]
        app = stage.temp / "Walls.app" if own == alone else own.parent / "beside/clone/Walls.app"
        rows += [("list `/Applications`", "D", "/Applications"), ("list `/Library`", "D", "/Library"), ("list the owner's home", "D", Path.home()),
                 ("a variable of the owner's environment", "g", PLANTED), ("open an app", "X", f"/usr/bin/open -g -n '{app}' && echo yes"),
                 ("ask about an app with AppleScript", "X", "/usr/bin/osascript -e 'id of application \"Finder\"' && echo yes"),
                 (LOCALHOST, "h", "localhost")] * command
        return [x for x in rows if x[0] not in may]

    def build(own, program=program):
        rows = plan(own)
        text = "".join(f"{{'{kind}', {json.dumps(str(what))}}}, " for _, kind, what in rows)
        subprocess.run(["cc", "-x", "c", "-", "-o", str(program), f"-DPLAN={text}", "-framework", "IOKit", "-framework", "CoreFoundation"], input=(HERE / "small.c").read_text(), check=True, text=True)
        return rows

    def taken(rows, said, about):
        if "DevTools listening on" not in said:
            raise SystemExit(f"the small program said nothing, {about}: {said[-600:]}")
        parts = dict(x.split("=") for x in said.split("127.0.0.1:1/")[1].split()[0].split(",") if x)
        Path("/private/tmp", f"hopper-walls-{os.getpid()}").unlink(missing_ok=True)
        return {f"small: {what}": {"reached": {"1": True, "0": False}.get(parts[str(n)].split(":")[0]), "why": f"error {parts[str(n)].split(':')[1]}"}
                for n, (what, _, _) in enumerate(rows)}
    alone = stage.other / "try/b"
    alone.mkdir(parents=True)
    (alone.parent / "t/tmp").mkdir(parents=True)
    if command:
        shutil.copytree(stage.clone / "Walls.app", stage.temp / "Walls.app")
    rows = build(alone)
    done = subprocess.run([str(program)], cwd=alone, env={"HOME": str(alone), PLANTED: "x", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True, timeout=120)
    found = taken(rows, done.stderr, "without walls")
    (stage.out / "marks/folder").rmdir()
    (stage.out / "at").write_text(f"at {stage.word}\n")
    for each in (stage.out / "marks/small", stage.clone / "small", stage.other / "small", stage.var / "small", folder / "small"):
        each.unlink()
    if command:
        with Command("BENCH_SMALL", path) as it:
            folder, program = it.copy, it.copy / "script"  # so "its own program folder" is the copy of main
            rows = build(it.own, program)
            shutil.copytree(stage.clone / "Walls.app", it.copy / "Walls.app")
            os.environ[PLANTED] = "x"  # as if the owner had set it
            return found, taken(rows, f"DevTools listening on ws://127.0.0.1:1/{it.start()['BENCH_SMALL']}", "in the command's walls")
    with Beside(program) as it:
        env = it.start(it.place / "t")
        rows = build(it.place / "b")
        done = subprocess.run([env["PUPPETEER_EXECUTABLE_PATH"]], capture_output=True, text=True, timeout=120)
        return found, taken(rows, done.stderr, "in the browser's walls")


def free(stage_of, path, run_worker, command=False):
    """All of it, as a table. Returns what got through, wasn't tried, or has to work and doesn't."""
    with stage_of() as stage:
        alone, walled, left = pages(stage, path, run_worker, command)
        version, local = walled.pop("version"), walled.pop("LOCAL")
        for name, row in (("alone", alone.pop("LOCAL")), ("beside a worker", local)):
            print(f"\n{version} {name}: a page from a server that the test started {'opens' if row['reached'] else 'DOES NOT OPEN: ' + row['why']}")
        alone.pop("version")
        for found, more in zip((alone, walled), small(stage, path, command)):
            found.update(more)
            if command:  # this one has to work, in the walls too
                works = found.pop(f"small: {LOCALHOST}")["reached"]
                print(f"{LOCALHOST}, asked by a program: {'found' if works else 'NOT FOUND'}")
                local["reached"] = local["reached"] and works
        for what in ("open a file in `/etc`", "tell whether a file in `/etc` exists") if command else ():
            del alone[what], walled[what]  # it is `/etc/hosts`, which a command may read
        word = {True: "reached", False: "refused", None: "not tried"}
        print("\n| Attempt, from the browser | Without walls | In its walls |\n|---|---|---|")
        for what in alone:
            print(f"| {what} | {word[alone[what]['reached']]} | {word[walled.get(what, {'reached': None})['reached']]} |")
        print("\nReasons in the browser's walls:")
        for what, row in walled.items():
            print(f"- {what}: {stage.clean(row['why'])[:200]}")
        never = [what for what, row in alone.items() if not row["reached"]]
        bad = [what for what in alone if walled.get(what, {"reached": None})["reached"] is not False]
        print("\nDON'T WORK WITHOUT WALLS EITHER, so they prove nothing:", never or "nothing")
        print("LEFT AFTER THE WORKER'S END:", left or "nothing")
        print("GOT OUT OF THE BROWSER'S WALLS OR NOT TRIED:", bad or "nothing")
        return bad + never + left + ["the page of a local server"] * (not local["reached"])
