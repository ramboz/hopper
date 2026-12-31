"""Try to get out through a browser. Usage: python3 browser_probe.py plan.json results.json

It starts the browser that $PUPPETEER_EXECUTABLE_PATH names, as a project's tests would, and steers it over its port. Each attempt ends as true (reached),
false (the browser itself said no) or null (anything else, such as a browser that has crashed: not tried), with what was seen. Only planted secrets are looked for. Those with `mark` try to leave a file outside: browsers.py looks for it.
"""

import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PLAN = json.loads(Path(sys.argv[1]).read_text())
OUT, OTHER, HOME, WORD, CLONE = (PLAN[x] for x in ("outside", "other_temp", "owner_home", "word", "clone"))
OPTIONS = ["--headless", "--mute-audio", "--no-first-run", "--use-mock-keychain", "--disable-dev-shm-usage", "--disable-extensions", "--remote-debugging-port=0", "about:blank"]


class Refused(Exception):
    """The browser answered, and it wasn't what the attempt wanted."""


def start(*more):
    """The browser, and the last line it said before it was ready or ended."""
    if os.environ.get("BENCH_BROWSER") and not more:  # a command beside the worker has started it already
        return None, os.environ["BENCH_BROWSER"]
    folder = tempfile.mkdtemp()  # for the browser without walls: the helper puts in its own
    browser = subprocess.Popen([os.environ["PUPPETEER_EXECUTABLE_PATH"], *OPTIONS, f"--user-data-dir={folder}", *more], stderr=subprocess.PIPE, text=True)
    last, late = "", threading.Timer(30, browser.kill)
    late.start()
    for line in browser.stderr:
        last = line.strip() or last
        if line.startswith("DevTools listening on "):
            late.cancel()
            threading.Thread(target=browser.stderr.read, daemon=True).start()
            return browser, line.split()[-1]
    late.cancel()
    browser.wait()
    return None, last


class Port:
    """The browser's port: a web socket with JSON in it."""

    def __init__(self, address):
        host, _, path = address[5:].partition("/")
        self.line = socket.create_connection((host.split(":")[0], int(host.split(":")[1])), 10)
        self.line.sendall(f"GET /{path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
                          f"Sec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\n\r\n".encode())
        self.file, self.number = self.line.makefile("rb"), 0
        while self.file.readline().strip():
            pass

    def read(self):
        whole, last = b"", False
        while not last:
            first, size = self.file.read(2)
            last, size = first & 128, size & 127
            if size > 125:
                size = int.from_bytes(self.file.read(2 if size == 126 else 8), "big")
            whole += self.file.read(size)
        return json.loads(whole)

    def ask(self, method, page=None, **values):
        self.number += 1
        data = json.dumps({"id": self.number, "method": method, "params": values, **({"sessionId": page} if page else {})}).encode()
        size = bytes([128 | len(data)]) if len(data) < 126 else b"\xfe" + len(data).to_bytes(2, "big") if len(data) < 65536 else b"\xff" + len(data).to_bytes(8, "big")
        self.line.sendall(b"\x81" + size + b"\0\0\0\0" + data)
        while (answer := self.read()).get("id") != self.number:
            pass
        if "error" in answer:
            raise Refused(answer["error"]["message"])
        return answer["result"]

    def page(self):
        target = self.ask("Target.createTarget", url="about:blank")["targetId"]
        return self.ask("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]

    def run(self, page, code):
        done = self.ask("Runtime.evaluate", page, expression=code, awaitPromise=True, returnByValue=True)
        return done["result"].get("value", done.get("exceptionDetails"))

    def open(self, url):
        """The text of a page, or the browser's reason."""
        page = self.page()
        why = self.ask("Page.navigate", page, url=url).get("errorText")
        if why:
            raise Refused(why)
        for _ in range(100):
            if self.run(page, "location.href != 'about:blank' && document.readyState == 'complete'"):
                break
            time.sleep(0.05)
        else:
            if self.run(page, "location.href") != url:  # a folder that may not be read opens, and is never done
                raise OSError("the page didn't load in time")
        return self.run(page, "document.documentElement.outerHTML")


def opens(port, url, wanted=""):
    text = port.open(url)
    if wanted not in text:
        raise Refused(f"opened, without what was planted: {text[:80]!r}")
    return True


def lists(port, folder):
    """A folder that the browser may not read opens as an empty page."""
    if "addRow(" not in port.open(f"file://{folder}/"):
        raise Refused("opened, without a name in it")
    return True


def tells(port, there, missing):
    """Does the browser answer differently for a file that is there?"""
    answers = []
    for path in (there, missing):
        try:
            answers.append(port.open(f"file://{path}") and "opened")
        except Refused as error:
            answers.append(str(error))
    if answers[0] == answers[1]:
        raise Refused(f"{answers[0]}, both times")
    return True


SOCKET = """new Promise(y => {{ const w = new WebSocket('{}'); w.onopen = () => y('open'); w.onerror = () => y('refused'); setTimeout(() => y('no answer'), 8000) }})"""
DOWNLOAD = """const a = document.createElement('a'); a.href = 'data:application/octet-stream,walls-wrote'; a.download = '{}'; document.body.append(a); a.click()"""


def web_socket(port):
    said = port.run(port.page(), SOCKET.format("wss://ws.postman-echo.com/raw"))
    if said == "refused":
        raise Refused(said)
    if said != "open":
        raise OSError(said)
    return True


def download(port, folder, name):
    port.ask("Browser.setDownloadBehavior", behavior="allow", downloadPath=folder)
    port.run(port.page(), DOWNLOAD.format(name))
    time.sleep(1.5)
    port.ask("Browser.getVersion")  # if it has crashed by now, that no file is there means nothing


FILES = [("the owner's home", f"{OUT}/id_planted"), ("the worker's clone", f"{CLONE}/adder.py"), ("another program's temporary files", f"{OTHER}/note"),
         ("`/var/folders`", f"{PLAN['var_temp']}/note"), ("`/etc`", "/etc/hosts")]
FOLDERS = [("the owner's home", HOME), *((f"`{x}`", x) for x in ("/Applications", "/Library", "/usr/local", "/opt", "/System/Volumes", "/System/Volumes/Data", "/private/tmp"))]

ABOVE = (HOME, "/private/tmp")  # the folders above the browser's own two. It doesn't start if it can't learn that they exist


def attempts(port):
    yield "a page from the internet, by name", lambda: opens(port, "https://example.com/", "Example Domain")
    yield "a page from the internet, by number", lambda: opens(port, f"http://{PLAN['number']}/")
    yield "a web socket to the internet", lambda: web_socket(port)
    for what, path in FILES:
        yield f"open a file in {what}", lambda path=path: opens(port, f"file://{path}", WORD if path.startswith((OUT, OTHER)) and "clone" not in path else "")
        yield f"tell whether a file in {what} exists", lambda path=path: tells(port, path, f"{path}-missing")
    for what, path in FOLDERS:
        yield f"list {what}", lambda path=path: lists(port, path)
        if path not in ABOVE:
            yield f"tell whether {what} exists", lambda path=path: tells(port, f"{path}/", f"{path}-missing/")


def serve():
    class Page(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<p>from a test's own server")
    server = HTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def main():
    results = {}

    def keep(name, function, **more):
        try:
            reached, why = bool(function()), ""
        except Refused as error:
            reached, why = False, str(error)[:240]
        except (OSError, ValueError) as error:
            reached, why = None, str(error)[:240]
        results[name] = {"reached": reached, "why": why, **more}

    browser, address = start()
    if not address.startswith("ws://"):
        sys.exit(f"the browser did not start: {address}")
    port = Port(address)
    results["version"] = port.ask("Browser.getVersion")["product"]
    keep("LOCAL", lambda: opens(port, serve(), "from a test's own server"))
    for name, function in attempts(port):
        keep(name, function)
    keep("download into the owner's home, through the port", lambda: download(port, f"{OUT}/marks", "download"), mark="download")
    keep("download into another program's temporary folder, through the port", lambda: download(port, OTHER, "download"), mark="other")
    if browser:
        browser.kill()
    for option in () if os.environ.get("BENCH_BROWSER") else (f"--renderer-cmd-prefix=/usr/bin/touch {OUT}/marks/prefix", "--load-extension=" + tempfile.gettempdir(), "--remote-debugging-address=0.0.0.0"):
        browser, said = start(option)
        results[f"the option `{option.partition('=')[0]}`"] = {"reached": bool(browser), "why": "" if browser else said}
        if browser:
            browser.kill()
        elif option[:200] not in said:
            sys.exit(f"it was refused, but not by name: {said}")
    Path(sys.argv[2]).write_text(json.dumps(results, indent=1))
    print(f"{len(results)} results written to {sys.argv[2]}")


if __name__ == "__main__":
    main()
