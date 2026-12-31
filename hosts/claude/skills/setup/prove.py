#!/usr/bin/env python3
"""Try servo.json and hopper.json of a branch before anybody relies on them.

    prove.py BRANCH acceptance/test_999_01.py FILE

A pretend slice is planned and built in copies of the project, judged by `servo check`, and its commands are run behind the
walls that hopper puts around a worker. It costs nothing: a stand-in answers Claude Code in place of a model, and no login is
used. It pushes nothing and changes nothing in the project. But as `servo check` always does, it runs the project's
commands as you. They run three times, so it says what it is doing, and how long each part took. FILE is an acceptance test
for the project's test runner that passes only if there is a `pretend.txt` in the folder that the tests run in. The second
argument is the name it gets, with 01 in it. Beside it comes the test of a second slice that isn't built yet, 02, which
is no code at all: a check that looks into `acceptance/` fails on it, as it would on real ones.

Exit 0: all is well. 1: something isn't, and the last lines say what.
"""

import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hopper import beside, browser, project, walls, worker  # noqa: E402
from hopper.log import NotStarted, Stop  # noqa: E402
from hopper.run import servo  # noqa: E402

SPEC = "docs/specs/999-pretend/spec.md"
SLICE = "docs/specs/999-pretend/slice-01-pretend.md"
TITLE = "feat: pretend (999-01)"
NOT_BUILT = "This is no code: ( It stands for the test of a slice that is not built yet. No check may look at it.\n"
wrong = []
not_built = []  # the name of that test


def begin(what):
    print(f"{'...':<7}{what}", flush=True)
    return time.time()


def tell(good, what, output="", seconds=None):
    print(f"{'ok' if good else 'WRONG':<7}{what}" + (f" ({max(0, seconds):.0f} s)" if seconds is not None else ""), flush=True)
    if not good:
        wrong.append(what)
        lines = output.strip().splitlines()[-40:]
        if any(name in output for name in not_built):
            lines.append(f"{not_built[0]} belongs to a slice that isn't built yet. No check may look into acceptance/, and `run_tests` runs only {{files}}")
        print("\n".join(f"       | {line}" for line in lines))
    return good


def git(*args, cwd):
    who = ["-c", "user.name=prove", "-c", "user.email=prove@localhost", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
    done = subprocess.run(["git", *who, *args], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise Stop(f"git {args[0]}: {done.stderr.strip()}")
    return done.stdout.strip()


def plan(copy, name, test):
    """The branch `plan` stands for main with a merged plan, `hopper/999-01` for good work, and `bad` for work that misses the point."""
    def commit(branch, files):
        git("checkout", "-q", "-b", branch, *(["plan"] if branch != "plan" else []), cwd=copy)
        for path, text in files.items():
            (copy / path).parent.mkdir(parents=True, exist_ok=True)
            (copy / path).write_text(text)
        git("add", "-f", *files, cwd=copy)
        git("commit", "-q", "-m", branch, cwd=copy)

    text = f"---\nstatus: ready\ntests: {name}\n---\n\n# 999-01: Pretend\n\n## Acceptance Criteria\n\n1. There is a pretend.txt.\n"
    done = text.replace("status: ready", "status: done")
    commit("plan", {SPEC: "---\nstatus: ready\n---\n\n# 999: Pretend\n", SLICE: text, name: test, not_built[0]: NOT_BUILT})
    commit("bad", {SLICE: done, "other.txt": "x\n"})
    commit("hopper/999-01", {SLICE: done, "pretend.txt": "x\n"})


def check(copy, *more):
    done = subprocess.run(servo("check", "--json", "--base", "plan", *more), cwd=copy, capture_output=True, text=True)
    try:
        return done.returncode, json.loads(done.stdout)["reasons"], done.stderr
    except (ValueError, KeyError):
        return None, [], done.stderr


def judge(copy, name):
    """What servo says. False if servo.json itself is wrong, as nothing else can be told then."""
    code, _, said = check(copy, "--static", "--head", "plan")
    if not tell(code == 3, "servo can work with servo.json", said):
        return False
    began = begin("servo judges a finished slice: setup, checks and its acceptance test")
    code, _, said = check(copy, "--head", "hopper/999-01", "--title", TITLE)
    tell(code == 0, "servo passes a finished slice: setup, checks and its acceptance test", said, time.time() - began)
    began = begin("servo judges a slice whose acceptance test has to fail: all of it again")
    code, reasons, said = check(copy, "--head", "bad", "--branch", "hopper/999-01", "--title", TITLE)
    caught = code == 1 and any(name in line and "tests failed" in line for line in reasons)
    tell(caught, "servo refuses a slice whose acceptance test fails", said, time.time() - began)
    return True


def stand_in(commands, started):
    """Answers in place of the model, and has Claude Code run each command, one after another. `started` gets the time of each."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()

        def do_POST(self):
            asked = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            turn = sum(m["role"] == "assistant" for m in asked.get("messages", []))
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "done"}, "end_turn"
            if asked.get("tools") and turn < len(commands):
                if turn not in started:
                    started[turn] = begin(f"behind the walls: {list(commands)[turn]}")
                block, stop = {"type": "tool_use", "id": f"toolu_{turn}", "name": "Bash", "input": {}}, "tool_use"
                delta = {"type": "input_json_delta", "partial_json": json.dumps({"command": list(commands.values())[turn], "timeout": 600000})}
            events = [
                {"type": "message_start", "message": {
                    "id": f"msg_{turn}", "type": "message", "role": "assistant", "model": asked.get("model"), "content": [],
                    "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}},
                {"type": "content_block_start", "index": 0, "content_block": block},
                {"type": "content_block_delta", "index": 0, "delta": delta},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 1}},
                {"type": "message_stop"}]
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            self.wfile.write("".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode())

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def rehearse(copy, place, wanted, rules, name):
    """hopper's own steps for a try, up to the worker, and then the project's commands in the worker's place."""
    setup = "`setup` of hopper.json, in the worker's environment"
    base, head = (git("rev-parse", branch, cwd=copy) for branch in ("plan", "hopper/999-01"))
    began = begin(setup)
    try:
        clone, temp = worker.make_clone(SimpleNamespace(settings=wanted, branch="plan", repo=copy / ".git"), place, "999-01", base, head)
    except NotStarted as e:
        return tell(False, setup, str(e), time.time() - began)
    tell(True, setup, seconds=time.time() - began)
    left = git("status", "--porcelain", cwd=clone)
    tell(not left, "what `setup` makes is in .gitignore, so no worker commits it", left)

    out = temp / "tmp"
    commands = {f"check {key}": command for key, command in rules["checks"].items()}
    commands["the acceptance test"] = rules["run_tests"].replace("{report}", str(out / "report.xml")).replace("{files}", name)
    for n, command in enumerate(commands.values()):
        (out / f"{n}.sh").write_text(command + "\n")
    if wanted["test_environment"].get("browser"):
        print(f"{'':<7}they get the browser of `test_environment`")
    if ours := beside.command(wanted, git("ls-tree", "-r", "--name-only", base, cwd=copy).splitlines()):
        print(f"{'':<7}beside them runs `{ours}`")
    started = {}
    server = stand_in({what: f"/bin/sh {out}/{n}.sh > {out}/{n}.out 2>&1; echo $? > {out}/{n}.code" for n, what in enumerate(commands)}, started)
    argv, env = walls.command(clone, temp, wanted["model"], 0.01, wanted["hosts"], worker.find_plugin(), wanted["tools"], wanted["local_servers"])
    found = browser.program(wanted)
    beside.prepare(ours, SimpleNamespace(settings=wanted, branch="plan", repo=copy / ".git", main=base), place)
    helper, more = beside.start(ours, wanted, place) if ours else browser.start(found, wanted, place, temp)
    env.update(more, ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}", ANTHROPIC_API_KEY="stand-in")
    code, said, errors = worker.supervise(argv, clone, env, wanted["minutes"], "Run the checks.", place, helper)
    server.shutdown()
    for n, what in enumerate(commands):
        last = out / f"{n}.code"
        ended = last.read_text().strip() if last.exists() else None
        seconds = last.stat().st_mtime - started[n] if ended and n in started else None
        why = (f"it did not end. One command of a worker may take 10 minutes, and all of them {wanted['minutes']} (`minutes`)" if n in started
               else "it did not run")
        output = (out / f"{n}.out").read_text(errors="replace") if ended else f"{why}. Claude Code: {code}\n{errors}\n{said[-600:]}"
        if not tell(ended == "0", f"behind the walls: {what}", output, seconds) and not wanted["local_servers"]:
            print("       | if the tests start a server, look at `local_servers` in hopper.json: it is off, so no port can be opened")


def main():
    if len(sys.argv) != 4 or "01" not in Path(sys.argv[2]).name:
        sys.exit(__doc__)
    branch, name, test = sys.argv[1], sys.argv[2], Path(sys.argv[3]).read_text()
    not_built.append("02".join(name.rsplit("01", 1)))
    place = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()  # as hopper does, for the walls want a short path
    copy = place / "project"
    try:
        top = git("rev-parse", "--show-toplevel", cwd=".")
        git("clone", "-q", "--no-hardlinks", "--branch", branch, top, str(copy), cwd=".")
        wanted, rules = (copy / file for file in ("hopper.json", "servo.json"))
        if tell(wanted.is_file() and rules.is_file(), f"{branch} has servo.json and hopper.json"):
            wanted = project.settings(wanted.read_text())
            tell('"hopper/' in rules.read_text(), "servo.json names `hopper/**` in `workers`")
            cap, rounds, owners = project.review_rules(rules.read_text())
            project.check_limit(wanted, cap, rounds)
            if cap and not owners or any(x == "your-login" or not re.fullmatch(r"[a-z\d][\w-]*", x) for x in owners):
                raise Stop("`owners` in servo.json has to name a GitHub login, or `servo review` refuses to work")
            plan(copy, name, test)
            if judge(copy, name):
                rehearse(copy, place, wanted, json.loads(rules.read_text()), name)
    except (Stop, walls.WallsError, OSError) as e:
        tell(False, str(e).replace(" on main", ""))
    finally:
        worker.remove(place)
    print(f"\n{len(wrong)} wrong: {'; '.join(wrong)}" if wrong else "\nAll is well.")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
