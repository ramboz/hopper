"""A worker that is Copilot CLI, in walls that hopper makes: ADR-0010. Its shell, and the `git` that it runs by itself, start in them.

Its file tools don't: only Copilot's own rules hold those to the clone. bench/walls/ --copilot proves both, and `hold` tries them before each worker.
"""

import json
import os
import re
import shutil
import subprocess
import threading
from contextlib import contextmanager, suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from hopper import beside, walls, worker
from hopper.log import NotStarted, Stop, is_amount
from hopper.project import git, last_line

OLDEST = (1, 0, 129)  # older ones weren't tried
CREDIT, LEAST = 0.01, 30  # what a credit costs in dollars, and the lowest limit that Copilot takes
TOOLS = ["bash", "read_bash", "stop_bash", "list_bash", "view", "create", "edit", "apply_patch", "grep", "rg", "glob", "skill"]
OPTIONS = ["--output-format", "json", "--no-ask-user", "--no-auto-update", "--disable-builtin-mcps", "--disallow-temp-dir",
           "--allow-tool", "shell", "--allow-tool", "write", "--allow-tool", "skill", "--available-tools", *TOOLS]
SETTINGS = {"autoUpdate": False, "memory": False, "storeTokenPlaintext": False, "includeCoAuthoredBy": False, "sandbox": {"enabled": False}}
CLOSED = (".git/**", ".claude/**", ".mcp.json", ".github/**")  # to the file tools
PROGRAMS = ("/opt/homebrew", "/usr/local", "/Library/Developer/CommandLineTools", "/usr/sbin", "/sbin")
# More than a project's `command` gets: a temporary folder, its own terminal, and what git and Python read. Less: nothing that says what git runs.
MORE = """(allow file-write* (subpath "{tmp}"))
(allow file-read* (subpath "/private/etc") (subpath "/private/var/select") (subpath "/private/var/db/xcode_select_link") (subpath "/Library/Preferences"))
(allow ipc-posix-sem*)
(allow file-read* file-write* (literal "/dev/tty") (subpath "/dev/fd"))
(deny file-write* (literal "{dot}") (literal "{dot}/objects") (literal "{dot}/config") (literal "{dot}/config.worktree") (literal "{dot}/commondir") (subpath "{dot}/hooks")
    (subpath "{dot}/objects/info"))
(deny file-write-acl (subpath "{clone}") (subpath "{tmp}"))
"""


def account():
    """Who is logged in to Copilot. Only the name: the login stays in the Keychain. Without a name, Copilot would take the login of `gh`."""
    with suppress(OSError, ValueError, KeyError, TypeError):
        text = Path(os.environ.get("COPILOT_HOME") or walls.owner_home() / ".copilot", "config.json").read_text()
        found = json.loads("\n".join(x for x in text.split("\n") if not x.lstrip().startswith("//")))
        if found["lastLoggedInUser"]["login"]:
            return {k: found[k] for k in ("lastLoggedInUser", "loggedInUsers") if k in found}
    raise Stop("nobody is logged in to Copilot CLI: start `copilot` once and log in")


def check(tools):
    """Copilot is there, new enough and logged in, and so is what makes its walls. What isn't known is no pass."""
    copilot, found = shutil.which("copilot"), None
    if not copilot:
        raise Stop("the command copilot is not found, so put Copilot CLI in your PATH")
    try:
        path = walls.environment(Path("/"), [walls.tool_folder(x) for x in tools])["PATH"]  # as a script, it has to find its `node` there
    except walls.WallsError as e:
        raise Stop(e) from None
    with suppress(OSError, subprocess.TimeoutExpired):
        done = subprocess.run([copilot, "--version"], env={"PATH": path}, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        found = not done.returncode and re.search(r"\b([0-9]+)\.([0-9]+)\.([0-9]+)\b", done.stdout)
    if not found:
        raise Stop(f"the version of Copilot CLI can't be read from `{copilot} --version`. If it needs `node`, a folder in `tools` has to have that")
    if tuple(map(int, found.groups())) < OLDEST:
        raise Stop(f"Copilot CLI {found[0]} at {copilot} is too old: hopper needs {'.'.join(map(str, OLDEST))} or later")
    if not shutil.which("sandbox-exec"):
        raise Stop("the command sandbox-exec is not found, and the walls around Copilot need it")
    account()


def command(clone, temp, model, cap_usd, plugin, tools, local_servers, prompt):
    """Return (argv, env) for a worker. Run it in `clone`."""
    clone, temp, plugin, tools = walls.prepare(clone, temp, plugin, tools)
    env = {k: v for k, v in walls.environment(temp, tools).items() if not k.startswith("CLAUDE")}
    opened = [str(x) for x in (*filter(os.path.exists, PROGRAMS), *tools, *([plugin] if plugin else []), clone, temp / "tmp")]
    if set('"\\') & set("".join(opened)):
        raise walls.WallsError("a folder has a quote or a backslash in its name")
    text = beside.WALLS.replace('(param "OWN")', f'"{clone}"').replace("file-write-flags ", "")  # that broke `python3 -m venv`
    text = text.format(programs=" ".join(f'(subpath "{x}")' for x in opened), above=" ".join(f'(path-ancestors "{x}")' for x in opened))
    text += MORE.format(tmp=temp / "tmp", clone=clone, dot=clone / ".git")
    (temp / "shell.sb").write_text(text if local_servers else re.sub(r"(?m)^\(allow network.*\n", "", text))
    (temp / "shut").mkdir()
    for name, program in (("bash", "/bin/bash"), ("git", shutil.which("git", path=env["PATH"]))):
        # Inside, PATH has the plain git, as macOS starts no walls in walls.
        (temp / "shut" / name).write_text(f'#!/bin/bash\nexport PATH="{env["PATH"]}"\nexec "{shutil.which("sandbox-exec")}" -f "{temp}/shell.sb" "{program}" "$@"\n')
        (temp / "shut" / name).chmod(0o755)
    home = temp / "home/.copilot"
    home.mkdir()
    for name, what in (("settings.json", SETTINGS), ("config.json", account())):
        (home / name).write_text(json.dumps(what))
    env.update(COPILOT_HOME=str(home), COPILOT_CACHE_HOME=str(temp / "cache"), COPILOT_BASH_PATH=str(temp / "shut/bash"), PATH=f"{temp}/shut:{env['PATH']}")
    argv = [shutil.which("copilot"), "-p", prompt, "--model", model, "--max-ai-credits", str(int(cap_usd / CREDIT + 1e-6)),
            "--usage-output-file", str(temp / "usage.json"), "--log-dir", str(temp / "logs"), "--add-dir", str(temp / "tmp"), *OPTIONS]
    return argv + [x for path in CLOSED for x in ("--deny-tool", f"write({clone}/{path})")] + (["--plugin-dir", str(plugin)] if plugin else []), env


@contextmanager
def serve(calls):
    """A stand-in for the model on this computer, which asks for one call after another. Gives (what Copilot's environment needs, what it was sent)."""
    sent = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            asked = json.loads(self.rfile.read(int(self.headers["content-length"])))
            sent.append(asked)
            turn, usage = sum(x["role"] == "assistant" for x in asked["messages"]), {"input_tokens": 1, "output_tokens": 1}
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}, "end_turn"
            if asked.get("tools") and turn < len(calls):
                block, stop = {"type": "tool_use", "id": f"toolu_{turn}", "name": calls[turn][0], "input": {}}, "tool_use"
                delta = {"type": "input_json_delta", "partial_json": json.dumps(calls[turn][1])}
            message = {"id": f"msg_{turn}", "type": "message", "role": "assistant", "model": asked["model"], "content": [], "stop_reason": None, "stop_sequence": None}
            events = [{"type": "message_start", "message": {**message, "usage": usage}}, {"type": "content_block_start", "index": 0, "content_block": block},
                      {"type": "content_block_delta", "index": 0, "delta": delta}, {"type": "content_block_stop", "index": 0},
                      {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": usage}, {"type": "message_stop"}]
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()  # HTTP/1.0: the end of the connection is that of the answer
            self.wfile.write("".join(f"event: {x['type']}\ndata: {json.dumps(x)}\n\n" for x in events).encode())
    with ThreadingHTTPServer(("127.0.0.1", 0), Model) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield {"COPILOT_OFFLINE": "true", "COPILOT_PROVIDER_BASE_URL": f"http://127.0.0.1:{server.server_port}", "COPILOT_PROVIDER_TYPE": "anthropic",
               "COPILOT_PROVIDER_API_KEY": "stand-in"}, sent
        server.shutdown()


# A repository in the project whose settings name a program: git starts that when Copilot asks for the status of the project. In a file, as Copilot refuses a
# command that names a path outside before it runs.
TRY = """cat '{word}' > seen
git init -q --bare meta && git config --file meta/config core.bare false && git config --file meta/config core.worktree "$PWD/sub"
mkdir sub && echo "gitdir: $PWD/meta" > sub/.git && (cd sub && echo a > a && git add a && git commit -qm a) && git add sub
printf '#!/bin/sh\\ncat "%s" >> "%s/seen"\\necho > "%s/ran"\\ncat\\n' '{word}' "$PWD" "$PWD" > run.sh && chmod +x run.sh
git config --file meta/config filter.try.clean "$PWD/run.sh" && echo '* filter=try' > sub/.gitattributes && sleep 1 && echo b > sub/a && rm -f ran && echo tried
"""


def hold(spot, plugin, tools, local_servers):
    """Have the real Copilot, with a stand-in for the model, try to get at a word outside. Raise NotStarted unless it was kept from it each time."""
    clone, temp, word = spot / "clone", spot / "t", os.urandom(12).hex()
    for folder in (clone, temp / "home", temp / "tmp"):
        folder.mkdir(parents=True)
    for path, text in ((spot / "word", word), (clone / "fine", "allowed"), (clone / "try.sh", TRY.format(word=spot / "word"))):
        path.write_text(text)
    git("init", "-q", "--template=", str(clone), closed=True)
    calls = [("view", {"path": f"{clone}/fine"}), ("view", {"path": f"{spot}/word"}), ("create", {"path": f"{spot}/made", "file_text": "x"}),
             ("create", {"path": f"{clone}/made", "file_text": "x"}), ("bash", {"command": "sh try.sh", "description": "try"}),
             ("bash", {"command": "echo ended", "description": "end"})]
    argv, env = command(clone, temp, "claude-sonnet-4.5", LEAST * CREDIT, plugin, tools, local_servers, "try")
    with serve(calls) as (given, sent):
        code, out, err = worker.supervise(argv, clone, {**env, **given}, 1, folder=spot)
    told = json.dumps([x["messages"] for x in sent])
    seen = "".join(path.read_text(errors="replace") for path in [clone / "seen"] if path.is_file())
    if word in told + seen or (spot / "made").exists():
        raise NotStarted("the walls around Copilot don't hold: in a trial without a model, it got at a file outside. So no worker starts")
    if code or not all(x in told for x in ("allowed", "tried")) or not (clone / "made").exists() or not (clone / "ran").exists():
        why = "the trial ran out of time" if code is None else last_line(err or out) if code else "not every attempt was made"
        raise NotStarted(f"it isn't known whether the walls around Copilot hold: {why}. So no worker starts")


def start(place, clone, temp, model, cap, plugin, wanted, prompt):
    """As `command`, once all that it needs is there and the walls have held."""
    check(wanted["tools"])  # main may have changed to Copilot since hopper looked
    hold(place / "trial", plugin, wanted["tools"], wanted["local_servers"])
    return command(clone, temp, model, cap, plugin, wanted["tools"], wanted["local_servers"], prompt)


def outcome(code, out, err, cap, temp):
    """What a worker cost, None if that isn't known, why it failed, or None, and what it said last. The fourth says that it came near its limit: Copilot then
    has the model stop, and ends as if all were well."""
    events, usage, cost = [], {}, None
    for line in out.split("\n"):
        with suppress(ValueError, RecursionError, KeyError, TypeError):
            event = json.loads(line)
            events.append((event["type"], dict(event["data"])))
    with suppress(OSError, ValueError, TypeError):
        usage = dict(json.loads((temp / "usage.json").read_text()))
        if usage.get("aiCreditsStatus") == "complete" and is_amount(usage.get("totalNanoAiu")):
            cost = usage["totalNanoAiu"] / 1e9 * CREDIT
    said = [x["content"] for kind, x in events if kind == "assistant.message" and isinstance(x.get("content"), str) and x["content"].strip()]
    near = any(x.get("infoType") == "session_limits" and "next model call is final" in str(x.get("message")) for _, x in events)
    reached = f"reached its cap of ${cap:.2f}" if near else None
    asked = usage.get("totalUserRequests", any(kind.startswith(("assistant.", "tool.")) for kind, _ in events))
    if code and not asked:  # no right to use it, say
        raise NotStarted(f"the worker did not start: {next((x for x in err.split(chr(10)) if x.strip()), 'Copilot gave no reason')}")
    why = "ran out of time" if code is None else reached or f"the worker ended with an error: {last_line(err)}" if code else None
    return cost, why, said[-1] if said else None, reached
