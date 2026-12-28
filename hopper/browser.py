"""A browser beside a worker, for tests that need one: behind the worker's walls, no browser starts on macOS. ADR-0007 has the rules.

hopper starts a helper, which is `main` here. The tests find SCRIPT where they look for a browser. It asks the helper, over a local port and with
the key of this try. The helper starts the browser in walls of its own, and keeps it for as long as that connection is open. bench/walls proves WALLS.
"""

import json
import os
import re
import secrets
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import suppress
from pathlib import Path

from hopper import walls, worker
from hopper.log import NotStarted, Stop
from hopper.project import last_line

MOST, LINES, PATIENCE, LONGEST = 6, 12, 5, 20_000  # browsers and connections at once, seconds until a request is there, and its characters
# What Puppeteer sets by itself, and three that many projects add.
PLAIN = set("""--allow-pre-commit-input --disable-background-networking --disable-background-timer-throttling
--disable-backgrounding-occluded-windows --disable-breakpad --disable-client-side-phishing-detection
--disable-component-extensions-with-background-pages --disable-crash-reporter --disable-default-apps --disable-dev-shm-usage
--disable-extensions --disable-hang-monitor --disable-infobars --disable-ipc-flooding-protection --disable-popup-blocking
--disable-prompt-on-repost --disable-renderer-backgrounding --disable-search-engine-choice-screen --disable-sync --enable-automation
--export-tagged-pdf --force-color-profile=srgb --generate-pdf-document-outline --headless --headless=new --hide-scrollbars
--metrics-recording-only --mute-audio --no-first-run --password-store=basic --use-mock-keychain about:blank --no-sandbox --disable-gpu""".split())
LISTS = re.compile(r"--(disable-features|enable-features|disable-blink-features)=[A-Za-z0-9,]*")
OURS = ("--remote-debugging-port=", "--user-data-dir=")  # taken, and then left out: the helper puts in its own

# All that the browser needs, found by leaving one thing out after another.
WALLS = """(version 1)
(deny default)
; macOS leaves these open unless they are named: other programs and their environment, the numbers that identify this Mac.
; The names of all files stay open: `getattrlist` tells them, and Chrome doesn't start without it
(deny process-info* process-info-codesignature nvram* iokit-get-properties file-map-executable)
(deny syscall-unix (syscall-number SYS_gethostuuid))
(deny system-mac-syscall (mac-policy-name "Sandbox"))
; programs: its own only
(allow process-fork)
(allow process-exec (subpath (param "APP")))
(allow signal process-info* (target same-sandbox))
; files: the system's libraries and fonts, its program and its own folder. Of a few others it can learn that they exist
(allow file-read-metadata (literal "/tmp") (literal "/var") (literal "/etc") (path-ancestors (param "APP")) (path-ancestors (param "OWN")))
(allow file-read* (literal "/") (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom") (literal "/dev/dtracehelper"))
(allow file-read* file-map-executable (subpath "/System/Library") (subpath "/System/Cryptexes") (subpath "/usr/lib") (subpath (param "APP")))
(allow file-read* (subpath "/usr/share") (subpath (param "OWN")))
(allow file-write* (subpath (param "OWN")) (literal "/dev/null"))
; the network: this computer only
(allow network-bind network-inbound (local ip "localhost:*"))
(allow network-outbound (remote ip "localhost:*"))
(allow network* (local unix-socket (subpath (param "OWN"))) (remote unix-socket (subpath (param "OWN"))))
; the system: facts about it, services with Chromium's own name, and one about power
(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "kern.os") (sysctl-name "kern.version") (sysctl-name "kern.hostname"))
(allow mach-register mach-lookup (global-name-prefix "org.chromium.Chromium."))
(allow iokit-open (iokit-user-client-class "RootDomainUserClient"))
"""

# In Perl, as `node` and `python3` may lie where the worker can't read. It is the worker's to change: that changes only what it asks for.
SCRIPT = r"""#!/usr/bin/perl
# Stands where the tests look for a browser. hopper starts the real one beside the worker, and this says what Chrome would say.
use strict; use IO::Socket::INET; use JSON::PP;
sub refuse { print STDERR "hopper's browser: $_[0]\n"; exit 1 }
$SIG{PIPE} = 'IGNORE';
my $line = IO::Socket::INET->new(PeerAddr => '127.0.0.1', PeerPort => %d) or refuse("nothing answers. It ends with the try");
print $line encode_json({key => "%s", args => \@ARGV}), "\n";
$line->flush;
my $answer = <$line> or refuse("no answer: too many ask at once, the request is too long, or no browser can be started");
$answer = decode_json($answer);
refuse($answer->{error}) if $answer->{error};
print STDERR "DevTools listening on $answer->{ws}\n";
1 while sysread($line, my $rest, 100);
"""


class Refused(Exception):
    """No browser. The script says why."""


def program(wanted):
    """The browser that hopper.json names, or None. Raise NotStarted if this computer can't start it."""
    asked = wanted["test_environment"].get("browser")
    if not asked:
        return None
    folder, name = os.path.split(asked["path"])
    try:
        found = walls.tool_folder(folder) / name
        why = ("isn't there" if not found.is_file() else "can't be run" if not os.access(found, os.X_OK) else
               "lies in a folder with another name" if not found.parent.name.startswith(name) else
               "needs the command sandbox-exec" if not shutil.which("sandbox-exec") else None)
    except walls.WallsError as e:
        why = f"can't be used: {str(e).partition(': ')[2]}"
    if why:
        raise NotStarted(f"`test_environment.browser` in hopper.json: {asked['path']} {why}")
    return found


def start(found, wanted, place, temp):
    """Start the helper for one try, and write the script. Returns its process, and what the worker's environment gets. Without a browser: nothing."""
    if not found:
        return None, {}
    code = "import sys; sys.path.insert(0, sys.argv[1]); from hopper import browser; browser.main(*sys.argv[2:])"
    helper = subprocess.Popen([sys.executable, "-IBc", code, str(Path(__file__).resolve().parents[1]), str(found), str(place)], cwd=place,
                              env={"PATH": os.environ.get("PATH", "")}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    script = temp / "tmp/browser"
    try:
        port, key = helper.stdout.readline().split()
        script.write_text(SCRIPT % (int(port), key))
        script.chmod(0o755)
    except (OSError, ValueError) as e:
        worker.stop({helper.pid: None})
        raise NotStarted(f"a browser can't be put beside the worker: {e}") from None
    return helper, {wanted["test_environment"]["browser"]["env"]: str(script)}


class Helper:
    """A process of its own, so that nothing a worker sends can keep hopper from stopping it."""
    def __init__(self, found, place):
        self.found, self.place, self.sandbox = Path(found), Path(place), shutil.which("sandbox-exec")
        self.key, self.live, self.lock, self.free = secrets.token_hex(16), set(), threading.Lock(), threading.Semaphore(LINES)
        (self.place / "browser.sb").write_text(WALLS)

    def listen(self, door):
        while True:
            with suppress(OSError):
                line = door.accept()[0]
                if self.free.acquire(blocking=False):
                    threading.Thread(target=self.serve, args=(line,), daemon=True).start()
                else:
                    line.close()

    def serve(self, line):
        """One browser, for as long as the script holds the line."""
        browser = own = None
        try:
            args = self.request(line)
            with self.lock:
                if len(self.live) >= MOST:
                    raise Refused("six are open already, and more can't be")
                own = tempfile.mkdtemp(prefix="b", dir=self.place)
                browser = self.launch(own, args)
                self.live.add(browser.pid)
            self.watch(line, browser)
        except Refused as e:
            with suppress(OSError):
                line.sendall(json.dumps({"error": str(e)}).encode() + b"\n")
        except Exception:  # it wasn't the script that asked, or the script is gone: no answer
            pass
        finally:
            if browser:
                with suppress(Stop):
                    worker.stop({browser.pid: None}, own, 0)
                browser.wait()
                with self.lock:
                    self.live.discard(browser.pid)
            if own:
                shutil.rmtree(own, ignore_errors=True)
            line.close()
            self.free.release()

    def request(self, line):
        """The options that the script was given, without those that the helper puts in itself."""
        data, end = b"", time.monotonic() + PATIENCE
        while not data.endswith(b"\n"):
            line.settimeout(max(0.01, end - time.monotonic()))
            data += (more := line.recv(4096))
            if not more or len(data) > LONGEST or time.monotonic() > end:
                raise ValueError("no request")
        asked = json.loads(data)
        if set(asked) != {"key", "args"} or not secrets.compare_digest(asked["key"].encode(), self.key.encode()) or type(asked["args"]) is not list:
            raise ValueError("not from the script")
        for option in asked["args"]:
            if option not in PLAIN and not LISTS.fullmatch(option) and not option.startswith(OURS):
                raise Refused(f"it doesn't take the option {option[:200]}")
        return [x for x in asked["args"] if not x.startswith(OURS)]

    def launch(self, own, args):
        return subprocess.Popen(
            [self.sandbox, "-D", f"APP={self.found.parent}", "-D", f"OWN={own}", "-f", str(self.place / "browser.sb"), str(self.found),
             *args, "--no-sandbox", "--remote-debugging-port=0", f"--user-data-dir={own}/p"],
            cwd=own, env={"HOME": own, "TMPDIR": own, "MAC_CHROMIUM_TMPDIR": own, "PATH": "/usr/bin:/bin"},
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)

    def watch(self, line, browser):
        """Tell the script where the browser listens. Return when one of the two has ended."""
        said, told = b"", False
        while True:
            ready = select.select([line, browser.stderr], [], [], 0.5)[0]
            if line in ready:  # the script sends nothing more, so it has ended
                return
            more = os.read(browser.stderr.fileno(), 65536) if ready else b""
            if not more and (ready or browser.poll() is not None):
                break
            said = b"" if told else (said + more)[-LONGEST:]
            if where := re.search(rb"^DevTools listening on (ws://127\.0\.0\.1:\d+/\S+)\n", said, re.M):
                line.sendall(json.dumps({"ws": where[1].decode()}).encode() + b"\n")
                told = True
        if not told:
            raise Refused(f"it did not start: {last_line(said.decode(errors='replace'))[:500]}")


def main(found, place):
    """The helper. hopper holds the other end of its input, which ends with hopper, however that ends."""
    helper, door = Helper(found, place), socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=helper.listen, args=(door,), daemon=True).start()
    print(door.getsockname()[1], helper.key, flush=True)
    sys.stdin.read()
    with helper.lock:  # so no other one starts
        worker.stop(dict.fromkeys(helper.live), None, 0)
        os._exit(0)
