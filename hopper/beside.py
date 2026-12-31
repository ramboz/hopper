"""A command of the project beside the worker, which starts what its tests need. ADR-0008 has the rules, and slice 011-01 what a script can count on.

hopper starts a watcher, which is `main` here. It starts the command in walls of its own, hands on what that prints, and ends it with hopper,
however that ends. bench/walls --command proves WALLS.
"""

import json
import os
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from contextlib import suppress
from pathlib import Path

from hopper import walls, worker
from hopper.log import NotStarted, Stop
from hopper.project import last_line

PATIENCE, LONGEST = 60, 20_000  # seconds until it has to be ready, and the characters of a line, or of its errors, that are kept

# As the browser's, with a little more: the system's small programs, the folders in `tools`, and the file that says what `localhost` is.
WALLS = """(version 1)
(deny default)
; macOS leaves these open unless they are named: other programs and their environment, the numbers that identify this Mac
(deny process-info* process-info-codesignature nvram* iokit-get-properties file-map-executable)
(deny syscall-unix (syscall-number SYS_gethostuuid))
(deny system-mac-syscall (mac-policy-name "Sandbox"))
; programs: the system's, those in `tools`, and those in its copy of main
(allow process-fork)
(allow process-exec (subpath "/bin") (subpath "/usr/bin") {programs})
(allow signal process-info* (target same-sandbox))
; files: the same, the system's libraries and fonts, the time zone, and its own folder. Of a few others it can learn that they exist
(allow file-read-metadata (literal "/tmp") (literal "/var") (literal "/etc") (path-ancestors (param "OWN")) {above})
(allow file-read* (literal "/") (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (literal "/dev/dtracehelper"))
(allow file-read* (literal "/private/etc/hosts") (subpath "/usr/share") (subpath (param "OWN")))
(allow file-read* (literal "/private/etc/localtime") (subpath "/private/var/db/timezone"))
(allow file-read* file-map-executable (subpath "/System/Library") (subpath "/System/Cryptexes") (subpath "/usr/lib"))
(allow file-read* file-map-executable (subpath "/bin") (subpath "/usr/bin") {programs})
(allow file-write* (subpath (param "OWN")) (literal "/dev/null"))
(deny file-write-flags file-write-acl (subpath (param "OWN")))
; the network: this computer only. A name is looked up in that file alone, as a question to a name server could carry data out
(allow network-bind network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
(allow network* (local unix-socket (subpath (param "OWN"))) (remote unix-socket (subpath (param "OWN"))))
; the system: facts about it, by name, as all of `sysctl` lists the programs that run. Then what Chromium needs
(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "kern.os") (sysctl-name-prefix "machdep.cpu.")
    (sysctl-name "kern.version") (sysctl-name "kern.hostname") (sysctl-name "sysctl.proc_translated"))
(allow mach-register mach-lookup (global-name-prefix "org.chromium.Chromium."))
(allow iokit-open (iokit-user-client-class "RootDomainUserClient"))
"""


def command(wanted, files):
    """The command that hopper.json names, or None. Raise NotStarted if it can't be started: `files` are those on main."""
    asked = wanted["test_environment"].get("command")
    if not asked:
        return None
    try:
        for tool in wanted["tools"]:
            walls.tool_folder(tool)
        why = ("needs the command sandbox-exec" if not shutil.which("sandbox-exec") else
               "names a file that isn't on main" if os.path.normpath(shlex.split(asked)[0]) not in files else None)
    except walls.WallsError as e:
        why = f"can't be started: {e}"
    if why:
        raise NotStarted(f"`test_environment.command` in hopper.json: {asked} {why}")
    return asked


def prepare(asked, project, place):
    """The copy of main that it runs in, set up as a worker's clone is, and its walls."""
    if asked:
        (place / "beside").mkdir()
        worker.make_clone(project, place / "beside", "beside", project.main, project.main)
        (place / "own").mkdir()


def start(asked, wanted, place):
    """Start it for one try. Returns the watcher, and what the worker's environment gets. Without a command: nothing."""
    if not asked:
        return None, {}
    code = "import sys; sys.path.insert(0, sys.argv[1]); from hopper import beside; beside.main(*sys.argv[2:])"
    given = json.dumps([asked, wanted["test_environment"].get("env") or [], [str(walls.tool_folder(x)) for x in wanted["tools"]]])
    watcher = subprocess.Popen([sys.executable, "-IBc", code, str(Path(__file__).resolve().parents[1]), str(place), given], cwd=place,
                               env={"PATH": os.environ.get("PATH", "")}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    said = {}
    try:
        said = json.loads(watcher.stdout.readline() or "{}")
    finally:
        if "env" not in said:
            worker.finish(watcher)
            worker.stop({watcher.pid: None}, place)
    if "env" not in said:
        raise NotStarted(f"{asked} did not get ready: {said.get('why', 'what watches it has ended')}")
    return watcher, said["env"]


def has_ended(watcher):
    """Did the command end before the worker, or its watcher? Ask when both have ended."""
    said = watcher.stdout.read()
    return "ended" in said or "leaving" not in said


class Watcher:
    """A process of its own, so that nothing the command prints can keep hopper from stopping it, and that it ends if hopper is killed."""
    def __init__(self, place, asked, names, tools):
        self.place, self.copy, self.own = place, place / "beside/clone", place / "own"
        self.names, self.found, self.errors = names, {}, b""
        self.told, self.ready, self.leaving = threading.Event(), False, False
        folders = {f"T{n}": folder for n, folder in enumerate([str(self.copy), *tools])}
        (place / "command.sb").write_text(WALLS.format(programs=" ".join(f'(subpath (param "{x}"))' for x in folders),
                                                       above=" ".join(f'(path-ancestors (param "{x}"))' for x in folders)))
        script, *words = shlex.split(asked)
        with socket.create_server(("127.0.0.1", 0)) as door:
            port = door.getsockname()[1]
        given = [x for name, folder in {**folders, "OWN": str(self.own)}.items() for x in ("-D", f"{name}={folder}")]
        self.process = subprocess.Popen(
            [shutil.which("sandbox-exec"), *given, "-f", str(place / "command.sb"), f"./{os.path.normpath(script)}", *words], cwd=self.copy,
            env={"HOME": str(self.own), "TMPDIR": str(self.own), "PATH": ":".join([*walls.programs(map(Path, tools)), "/usr/bin", "/bin"]), "PORT": str(port)},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        self.known = {self.process.pid: None}

    def listen(self):
        for line in iter(lambda: self.process.stdout.readline(LONGEST), b""):
            line = line.decode(errors="replace").rstrip("\n")
            name, _, value = line.partition("=")
            if line == "ready":
                self.ready = True
                break
            if name in self.names and "\0" not in value:
                self.found[name] = value
        self.told.set()
        while os.read(self.process.stdout.fileno(), 65536):
            pass

    def complain(self):
        while more := os.read(self.process.stderr.fileno(), 65536):
            self.errors = (self.errors + more)[-LONGEST:]

    def leave(self):
        """hopper holds the other end of the input, which ends with hopper, however that ends."""
        sys.stdin.read()
        self.leaving = True
        say("leaving")
        try:
            for known, folder in ((self.known, self.own), ({}, self.copy)):
                with suppress(Stop):
                    worker.stop(known, folder, 0)
            worker.remove(self.own)
            worker.remove(self.place / "beside")
            (self.place / "command.sb").unlink()
        finally:  # also if hopper has removed the folder
            os._exit(0)

    def report(self):
        """Tell hopper the names or why it isn't ready, and later that it has ended."""
        why = self.why()
        say({"why": why} if why else {"env": self.found})
        if not why:
            self.process.wait()
            if not self.leaving:
                say("ended")

    def why(self):
        late = time.monotonic() + PATIENCE
        while not self.told.wait(0.2) and self.process.poll() is None and time.monotonic() < late:
            pass
        self.told.wait(0.5)  # if it ended, for what it said. What it started may hold its output open for long
        lacking = [x for x in self.names if x not in self.found]
        if self.ready and not lacking:
            return None
        time.sleep(0.2)  # for its last words
        what = f"it printed no {lacking[0]}" if self.ready else "it ended" if self.told.is_set() or self.process.poll() is not None else f"{PATIENCE} seconds are over"
        return f"{what}: {last_line(self.errors.decode(errors='replace'))[:500]}"


def say(what):
    with suppress(OSError):  # hopper may be gone. Then `leave` ends it all
        os.write(1, json.dumps(what).encode() + b"\n")


def main(place, given):
    signal.signal(signal.SIGTERM, lambda *_: None)  # hopper sends it as well, and `leave` has to finish
    it = Watcher(Path(place), *json.loads(given))
    for part in (it.listen, it.complain, it.leave, it.report):
        threading.Thread(target=part, daemon=True).start()
    while True:
        if not it.leaving:
            it.known = worker._family(it.known)[0]  # what leaves the group is known as long as its parent lives
        time.sleep(0.2)
