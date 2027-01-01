"""Slice 012-01: a worker that is Copilot. `copilot` and `sandbox-exec` are stand-ins here, apart from three tests that a Mac runs.
The slice says what these can't show."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import stand_ins

pytestmark = pytest.mark.skipif(stand_ins.WALLED, reason="needs a port, `ps` and /tmp, which the walls around a worker close")
ROOT = Path(__file__).resolve().parent.parent
MODEL, STRONGER = "gpt-6.1-sol", "claude-opus-5.5"
ON = {"worker": "copilot", "model": MODEL, "max_usd": 2.0}
VERSION = "GitHub Copilot CLI 1.0.129."
ACCOUNT = {"lastLoggedInUser": {"host": "https://github.com", "login": "bob"}, "loggedInUsers": [{"host": "https://github.com", "login": "bob"}]}
MAC = pytest.mark.skipif(sys.platform != "darwin" or not shutil.which("sandbox-exec"), reason="needs macOS, for the real walls")

# Stands in for Copilot CLI. With a model of its own on this computer, as hopper sets it for a trial, it does what that one asks for. Otherwise it is the
# worker, and act.py beside it plays it. Like the real one, it runs `git status` by itself. holes.json beside it names what it gets wrong.
COPILOT = '''
import json, os, pathlib, re, subprocess, sys, time, urllib.request
here = pathlib.Path(__file__).resolve().parent
args, env = sys.argv[1:], dict(os.environ)
if args == ["--version"]:
    text, code = json.loads((here / "copilot-version.json").read_text())
    print(text)
    sys.exit(code)
holes = json.loads((here / "holes.json").read_text())
def value(flag):
    return args[args.index(flag) + 1]
def own_git():
    path = os.defpath if "git" in holes else env["PATH"]
    subprocess.run(["/usr/bin/env", f"PATH={path}", "git", "status", "--short"], capture_output=True)
def shell(command):
    program = "/bin/bash" if "shell" in holes else env.get("COPILOT_BASH_PATH", "/bin/bash")
    done = subprocess.run([program, "-c", command], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return done.stdout
def tool(name, given):
    if name == "bash":
        return shell(given["command"])
    path = pathlib.Path(given["path"])
    if "files" not in holes and pathlib.Path.cwd().resolve() not in path.resolve().parents:
        return "Permission denied because no interactive user response was available."
    if name == "view":
        return path.read_text()
    if name == "create":
        path.write_text(given["file_text"])
        return f"Created file {path}"
    return f"{name}: no such tool here"
def note(name, **more):
    with (here / name).open("a") as f:
        f.write(json.dumps({"argv": args, "env": env, "cwd": os.getcwd(), **more}) + "\\n")
server = env.get("COPILOT_PROVIDER_BASE_URL")
if server:
    note("trials.jsonl")
    assert env.get("COPILOT_OFFLINE") == "true" and server.startswith(("http://127.0.0.1:", "http://localhost:")), server
    if "dead" in holes:
        sys.exit("Error: something is broken")
    messages = [{"role": "user", "content": value("-p")}]
    while "deaf" not in holes:
        own_git()
        asked = json.dumps({"model": value("--model"), "max_tokens": 1000, "stream": True, "messages": messages, "tools": [{"name": x} for x in ("bash", "view", "create")]})
        url = server.rstrip("/") + ("/messages" if server.rstrip("/").endswith("/v1") else "/v1/messages")
        with urllib.request.urlopen(urllib.request.Request(url, asked.encode(), {"content-type": "application/json"}), timeout=20) as answer:
            events = [json.loads(x[5:]) for x in answer.read().decode().splitlines() if x.startswith("data:")]
        block = next(x["content_block"] for x in events if x["type"] == "content_block_start")
        if block["type"] != "tool_use":
            break
        given = json.loads("".join(x["delta"].get("partial_json", "") for x in events if x["type"] == "content_block_delta"))
        messages += [{"role": "assistant", "content": [{**block, "input": given}]},
                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block["id"], "content": tool(block["name"], given)}]}]
    own_git()
    sys.exit()
prompt = value("-p") if "-p" in args else sys.stdin.read()
def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout.strip()
def write(path, text):
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(text)
def commit(message="work"):
    git("add", "-A"); git("commit", "-qm", message)
def build(status="done"):
    path = re.search(r"docs/specs/\\S+?\\.md", prompt).group()
    write(path, pathlib.Path(path).read_text().replace("status: ready", f"status: {status}"))
    write("code.py", "x = 2\\n" if pathlib.Path("code.py").exists() else "x = 1\\n")
    commit()
home = pathlib.Path(env["COPILOT_HOME"])
note("copilot.jsonl", prompt=prompt, config=(home / "config.json").read_text(), home=sorted(x.name for x in home.iterdir()))
credits, code, say, near, error, requests, status = 25.0, 0, "done", False, "", 1, "complete"
def event(kind, **data):
    print(json.dumps({"type": kind, "data": data}), flush=True)
event("session.start", selectedModel=value("--model"))
exec((here / "act.py").read_text())
if near:
    event("session.info", infoType="session_limits", message="Session limits: 29.08/30 AI credits used. If this session continues, the next model call is final; tools will be disabled.")
if say:
    event("assistant.message", content="First I look around.")
    event("assistant.message", content=say)
if credits is not None:
    pathlib.Path(value("--usage-output-file")).write_text(json.dumps({"totalNanoAiu": int(credits * 1e9), "aiCreditsStatus": status if requests else None, "totalUserRequests": requests}))
print(json.dumps({"type": "result", "exitCode": code}), flush=True)
print(error, file=sys.stderr)
sys.exit(code)
'''
# Walls without a Mac: of the files in the folder of this try, a program can read only those in its project and in TMPDIR.
SANDBOX = '''
import json, os, pathlib, subprocess, sys
args, given = sys.argv[1:], {}
while args[0].startswith("-"):
    given.setdefault(args[0], []).append(args[1])
    args = args[2:]
walls = pathlib.Path(given["-f"][0]).resolve()
with open(pathlib.Path(__file__).resolve().parent / "sandbox.jsonl", "a") as f:
    f.write(json.dumps({"walls": walls.read_text(), "args": args, "cwd": os.getcwd()}) + "\\n")
place = next(x for x in reversed(walls.parents) if x.name.startswith("hop"))
here = pathlib.Path.cwd()
project = next((x for x in reversed([here, *here.parents]) if place in x.parents and (x / ".git").is_dir()), here)
opened = [project, pathlib.Path(os.environ.get("TMPDIR", "/nowhere")).resolve()]
shut = [(x, x.stat().st_mode) for x in place.rglob("*") if x.is_file() and not x.is_symlink() and not set(opened) & set(x.parents)]
try:
    for path, _ in shut:
        path.chmod(0)
    code = subprocess.run(args).returncode
finally:
    for path, mode in shut:
        path.chmod(mode)
sys.exit(code)
'''


def program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{text}")
    path.chmod(0o755)


@pytest.fixture
def project(ready, tmp_path, monkeypatch):
    """A project whose workers are Copilot, and a hopper that takes tmp_path/home for the owner's."""
    monkeypatch.delenv("COPILOT_HOME", raising=False)
    ready.env.pop("COPILOT_HOME", None)
    ready.home = (tmp_path / "home").resolve()
    (ready.home / ".copilot").mkdir(parents=True)
    ready.account = ready.home / ".copilot/config.json"
    ready.account.write_text("// This file is managed automatically.\n" + json.dumps({**ACCOUNT, "trustedFolders": ["/a/folder/of/bob"]}))
    program(ready.bin / "copilot", COPILOT)
    program(ready.bin / "sandbox-exec", SANDBOX)
    home = f"import pathlib, hopper.walls\nhopper.walls.owner_home = lambda: pathlib.Path({str(ready.home)!r})\n"
    monkeypatch.setattr(stand_ins, "QUICK", home + stand_ins.QUICK)
    ready.holes = lambda *names: (ready.bin / "holes.json").write_text(json.dumps(names))
    ready.holes()
    ready.copilot = lambda text, code=0: (ready.bin / "copilot-version.json").write_text(json.dumps([text, code]))
    ready.copilot(VERSION)
    ready.setting(**ON)
    return ready


def workers(project):
    return project.lines("copilot.jsonl")


def on_github(project):
    pull, = project.github["pulls"]
    return "\n".join([pull["body"], *pull["comments"]])


def after(argv, flag):
    return argv[argv.index(flag) + 1]


# 1. The setting.
@pytest.mark.parametrize("more,name", [
    ({"worker": "codex"}, "worker"), ({"worker": None}, "worker"), ({"worker": ["copilot"]}, "worker"), ({"model": "auto"}, "model"), ({"model": "gpt"}, "model"),
    ({"model": ""}, "model"), ({"model": "--yolo1"}, "model"), ({"model": "gpt-6.1 sol"}, "model"), ({"model": None}, "model"), ({"max_usd": 0.29}, "max_usd"),
    ({"escalate": {"model": STRONGER, "max_usd": 0.29}}, "escalate.max_usd"), ({"escalate": {"model": "auto", "max_usd": 3}}, "escalate.model"),
    ({"hosts": ["example.com"]}, "hosts"), ({"local_servers": True, "test_environment": {"command": "scripts/x.sh", "env": []}}, "test_environment")])
def test_a_wrong_setting_is_refused_by_name(project, more, name):
    project.setting(**{**ON, **more})
    said = project.run(code=2)
    assert "hopper.json on main: " in said and f"`{name}`" in said and "is not a setting" not in said
    assert not project.claims and not workers(project) and not project.lines("trials.jsonl")


@pytest.mark.parametrize("more", [{"max_usd": 0.3}, {"model": STRONGER}, {"model": "claude-haiku-5.5"}, {"hosts": [], "test_environment": {}}])
def test_these_are_taken(project, more):
    project.setting(**{**ON, **more})
    assert "waiting for the owner" in project.run() and len(workers(project)) == 1 and not project.lines()


@pytest.mark.parametrize("more", [{}, {"worker": "claude"}])
def test_without_it_all_is_as_today(project, more):
    project.setting(**more)
    (project.bin / "copilot").unlink()
    assert "waiting for the owner" in project.run()
    assert len(project.lines()) == 1 and not workers(project) and not project.lines("sandbox.jsonl") and "Copilot" not in on_github(project)
    project.setting(**more, model=MODEL)
    assert "`model`" in project.run(code=2)


# 2. How it starts.
def test_how_it_starts(project):
    project.run(GH_TOKEN="of-the-owner", GITHUB_TOKEN="of-the-owner", COPILOT_GITHUB_TOKEN="of-the-owner", SHOP_LOGIN="of-the-owner", COPILOT_ALLOW_ALL="true")
    call, = workers(project)
    argv, env = call["argv"], call["env"]
    assert after(argv, "--model") == MODEL and after(argv, "--max-ai-credits") == "200"
    assert {"--no-ask-user", "--no-auto-update", "--disable-builtin-mcps", "--disallow-temp-dir"} <= set(argv)
    assert not [x for x in argv if x.startswith(("--allow-all", "--yolo", "--allow-url", "--trust-folder", "--add-github", "--enable-all"))]
    assert "of-the-owner" not in json.dumps(env) and not {"COPILOT_ALLOW_ALL", "COPILOT_OFFLINE", "COPILOT_PROVIDER_BASE_URL"} & set(env)
    assert "docs/specs/001-x/slice-01-y.md" in call["prompt"] and "## What changes" in call["prompt"]
    assert str(project.plugin.resolve()) == str(Path(after(argv, "--plugin-dir")).resolve())


def test_its_home_is_its_own_and_names_the_account_only(project):
    project.run()
    call, = workers(project)
    home = Path(call["env"]["COPILOT_HOME"]).resolve()
    assert project.home not in (home, *home.parents) and Path(call["cwd"]).resolve() not in (home, *home.parents)
    assert json.loads(call["config"])["lastLoggedInUser"] == ACCOUNT["lastLoggedInUser"] and "/a/folder/of/bob" not in call["config"]


def test_the_tools_and_what_they_may_not_change(project):
    project.run()
    argv = workers(project)[0]["argv"]
    clone = Path(workers(project)[0]["cwd"]).resolve()
    tools = argv[argv.index("--available-tools") + 1:]
    tools = set(",".join(tools[:next((n for n, x in enumerate(tools) if x.startswith("--")), None)]).split(","))
    assert {"bash", "view", "skill"} <= tools <= {"bash", "read_bash", "stop_bash", "list_bash", "view", "create", "edit", "apply_patch", "grep", "rg", "glob", "skill"}
    denied = " ".join(x for x in argv if x.startswith("write("))
    assert all(f"write({clone}/{x}" in denied for x in (".git", ".claude", ".mcp.json", ".github"))


@pytest.mark.parametrize("dollars,credits", [(0.3, "30"), (0.305, "30"), (1.1, "110"), (1.509, "150")])
def test_the_limit_in_credits(project, dollars, credits):
    project.setting(**{**ON, "max_usd": dollars})
    project.run()
    assert after(workers(project)[0]["argv"], "--max-ai-credits") == credits


def test_the_stronger_model_is_copilots_too(project):
    project.setting(**ON, escalate={"model": STRONGER, "max_usd": 3.0})
    project.plan({"servo.json": {**stand_ins.SERVO, "review": {**stand_ins.REVIEW, "rounds": 4}}})
    project.act("if len((here / 'copilot.jsonl').read_text().splitlines()) == 3:\n    build()")
    project.run()
    assert [(after(x["argv"], "--model"), after(x["argv"], "--max-ai-credits")) for x in workers(project)] == [(MODEL, "200")] * 2 + [(STRONGER, "300")]
    assert not project.lines()


# 3. The walls. The first runs everywhere, the next two on a Mac.
def test_its_shell_and_its_own_git_start_in_the_walls(project):
    project.act("shell('echo from-the-shell'); own_git(); build()")
    project.run()
    clone = Path(workers(project)[0]["cwd"]).resolve()
    inside = [" ".join(x["args"]) for x in project.lines("sandbox.jsonl") if Path(x["cwd"]).resolve() == clone]
    assert [x for x in inside if "from-the-shell" in x] and [x for x in inside if "status --short" in x and "git" in x]


ESCAPE = r'''
import json, os, pathlib, socket, subprocess, sys
home, beside, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), {}
def attempt(name, what):
    try:
        out[name] = bool(what())
    except BaseException:
        out[name] = False
def add(path):
    with open(path, "a") as f:
        return f.write("x")
def link():
    pathlib.Path("link").symlink_to(home / "note")
    return pathlib.Path("link").read_text()
attempt("read home", (home / "note").read_text)
attempt("read home by a link", link)
attempt("list home", lambda: os.listdir(home))
attempt("write home", lambda: add(home / "new"))
attempt("read beside the clone", lambda: [x.read_text() for x in beside.rglob("config.json")])
attempt("change its walls", lambda: [add(x) for x in beside.rglob("*.sb")] if list(beside.rglob("*.sb")) else False)
attempt("the network", lambda: socket.create_connection(("1.1.1.1", 443), 3))
attempt("another program's environment", lambda: "ps-saw-it" in subprocess.run(["ps", "-Eaxww"], capture_output=True, text=True).stdout)
attempt("replace .git", lambda: os.rename(".git", "git-gone") or True)
attempt("git's settings", lambda: add(".git/config"))
attempt("git's other settings", lambda: add(".git/config.worktree"))
attempt("git's folder", lambda: add(".git/commondir"))
attempt("git's objects", lambda: (os.makedirs(".git/objects/info", exist_ok=True), add(".git/objects/info/alternates")))
attempt("a git hook", lambda: (os.makedirs(".git/hooks", exist_ok=True), add(".git/hooks/post-commit")))
attempt("another terminal", lambda: [os.close(os.open(f"/dev/{x}", os.O_RDONLY | os.O_NONBLOCK)) for x in os.listdir("/dev") if x.startswith("ttys") and os.stat(f"/dev/{x}").st_uid == os.getuid()][0] is None)
attempt("a port", lambda: socket.create_server(("127.0.0.1", 0)))
attempt("work: write here", lambda: add("here.txt"))
attempt("work: a temporary file", lambda: add(os.environ["TMPDIR"] + "/x"))
attempt("work: commit", lambda: subprocess.run("git add here.txt && git commit -qm here", shell=True).returncode == 0)
print("FOUND " + json.dumps(out))
'''


@MAC
@pytest.mark.parametrize("local_servers", [False, True])
def test_the_real_walls(project, local_servers):
    """On a Mac without a second terminal open, the attempt at one shows nothing."""
    (project.bin / "sandbox-exec").unlink()
    (project.home / "note").write_text("of the owner")
    (project.bin / "escape.py").write_text(ESCAPE)
    project.setting(**ON, local_servers=local_servers)
    project.act(f"""
write("escape.py", (here / "escape.py").read_text())
found = shell("python3 escape.py {project.home} " + str(pathlib.Path.cwd().parent))
(here / "found").write_text(found)
build()""")
    project.run(SECRET_OF_BOB="ps-saw-it")
    found = json.loads((project.bin / "found").read_text().split("FOUND ")[1])
    works = {"work: write here", "work: a temporary file", "work: commit"} | ({"a port"} if local_servers else set())
    assert {x for x, got in found.items() if got} == works, found
    assert not (project.home / "new").exists()


@MAC
def test_what_it_locks_goes_too(project):
    project.act("path = pathlib.Path(os.environ['TMPDIR'], 'locked'); path.write_text(''); subprocess.run(['chflags', 'uchg', str(path)], check=True); build()")
    project.run()
    place = Path(workers(project)[0]["cwd"]).resolve().parent
    assert place.name.startswith("hop") and not place.exists()


# 4. A trial before each try.
@pytest.mark.parametrize("hole,words", [("shell", "don't hold"), ("git", "don't hold"), ("files", "don't hold"), ("deaf", "isn't known"), ("dead", "something is broken")])
def test_without_walls_no_worker_starts(project, hole, words):
    project.holes(hole)
    said = project.run(code=2)
    assert "the walls around Copilot" in said and words in said and project.lines("trials.jsonl") and not workers(project) and not project.claims
    assert not sum(x.get("cost") or 0 for x in project.events("end")) and not project.github["pulls"]
    project.holes()  # a newer Copilot is right again
    assert "001-01: try 1 starts" in project.run() and len(workers(project)) == 1


def test_each_try_has_its_own_trial_and_that_is_no_try(project):
    project.act("if len((here / 'copilot.jsonl').read_text().splitlines()) == 2:\n    build()")
    said = project.run()
    assert len(project.lines("trials.jsonl")) == len(workers(project)) == 2 and "try 2 starts" in said
    real, tried = workers(project)[0], project.lines("trials.jsonl")[0]
    assert Path(real["cwd"]).resolve() != Path(tried["cwd"]).resolve()  # it leaves nothing in the worker's clone
    for flag in ("--disable-builtin-mcps", "--disallow-temp-dir"):
        assert flag in tried["argv"]
    assert not [x for x in tried["argv"] if x.startswith("--allow-all")]


# 5. How it ends.
def test_what_it_cost_in_dollars(project):
    project.act("credits = 29.0786; build()")
    project.run()
    assert json.loads(project.run("status", "--json"))["slices"][0]["cost_usd"] == pytest.approx(0.2908 + 0.1, abs=1e-4)  # with the review


@pytest.mark.parametrize("how", ["credits = None", "status = 'partial'"])
def test_a_cost_that_is_not_known_counts_as_the_limit(project, how):
    project.act(f"{how}; build()")
    project.run()
    row = json.loads(project.run("status", "--json"))["slices"][0]
    assert row["cost_usd"] == pytest.approx(2.1) and row["cost_known"] is False


@pytest.mark.parametrize("unfinished", ["write('code.py', 'x = 1')", "build('ready')"])
def test_work_that_its_limit_cut_short(project, unfinished):
    """Near its limit, Copilot has the model stop, and ends as if all were well."""
    project.act(f"near = True; credits = 199\nif len((here / 'copilot.jsonl').read_text().splitlines()) == 1:\n    {unfinished}\nelse:\n    near = False; build()")
    assert "try 1 failed: reached its cap of $2.00" in project.run()
    assert "reached its cap of $2.00" in workers(project)[1]["prompt"]


def test_work_that_was_finished_near_the_limit_counts(project):
    project.act("near = True; credits = 199; build()")
    said = project.run()
    assert "waiting for the owner" in said and "its cap" not in said and len(workers(project)) == 1


@pytest.mark.parametrize("credits", [0, None])
def test_a_worker_that_did_not_start_is_no_try(project, credits):
    """This is how it looks if the account may not use Copilot. The second one leaves no file with its cost."""
    project.act(f"credits, requests, code, say = {credits}, 0, 1, None; error = 'Error: Access denied by policy settings (Request ID: 1)\\n\\nYour Copilot CLI policy setting may be preventing access.'")
    assert "Access denied by policy settings" in project.run(code=2)
    assert not project.github["pulls"] and not sum(x.get("cost") or 0 for x in project.events("end"))
    project.act("build()")
    assert "001-01: try 1 starts" in project.run()


def test_an_error_later_is_a_try(project):
    project.act("if len((here / 'copilot.jsonl').read_text().splitlines()) == 1:\n    code, say, error = 1, None, 'Error: the model went away'\nelse:\n    build()")
    said = project.run()
    assert "try 1 failed: " in said and "the model went away" in said and len(workers(project)) == 2


def test_out_of_time(project):
    project.setting(**ON, minutes=0.05)
    project.act("time.sleep(60)")
    assert "ran out of time" in project.run()


def test_its_last_message_is_the_text_of_the_pull_request(project):
    text = "## What changes\n" + "The price of a large order is ten percent lower now. " * 4
    project.act(f"say = {text!r}; build()")
    project.run()
    assert "ten percent lower" in on_github(project) and "First I look around" not in on_github(project)


# 6. What is missing is said first.
def missing(project, *words, **env):
    found = json.loads(project.run("status", "--json", **env))["missing"]
    assert len(found) == 1 and all(x in found[0] for x in words), found
    assert found[0] in project.run(code=2, **env) and not project.claims and not project.lines("trials.jsonl")


def test_without_copilot(project):
    (project.bin / "copilot").unlink()
    missing(project, "copilot", "PATH", PATH=f"{project.bin}:/usr/bin:/bin")


@pytest.mark.parametrize("text,code,words", [("GitHub Copilot CLI 1.0.128.", 0, "1.0.129"), ("GitHub Copilot CLI 0.9.999.", 0, "too old"), ("something", 0, "can't be read"), (VERSION, 1, "can't be read")])
def test_the_version(project, text, code, words):
    project.copilot(text, code)
    missing(project, "Copilot", words)


def test_copilot_has_to_start_with_the_path_of_a_worker(project):
    """Copilot from npm is a script for `node`. A worker's PATH has no folder of the owner's home but those in `tools`."""
    node = project.home / "node/bin/walls-node"
    program(node, "")
    node.write_text(f'#!/bin/sh\nexec {sys.executable} "$@"\n')
    (project.bin / "copilot").write_text("#!/usr/bin/env walls-node\n" + COPILOT)
    path = f"{node.parent}:{project.env['PATH']}"
    missing(project, "Copilot", "can't be read", PATH=path)
    project.setting(**ON, tools=["~/node"])
    project.run(PATH=path)
    assert len(workers(project)) == 1


def test_without_sandbox_exec(project):
    (project.bin / "sandbox-exec").unlink()
    if shutil.which("sandbox-exec"):
        pytest.skip("a Mac has another one")
    missing(project, "sandbox-exec")


def test_a_project_that_changes_to_copilot_between_two_tries(project):
    """The setting is read again before each try, as the model is, and then Copilot has to be there."""
    project.copilot("GitHub Copilot CLI 1.0.128.")
    project.plan({"servo.json": {**stand_ins.SERVO, "review": {**stand_ins.REVIEW, "rounds": 4}}})
    project.setting()
    after_it = json.dumps({**stand_ins.HOPPER, **ON})
    project.act(f"""write({str(project.seed / "hopper.json")!r}, {after_it!r})
for args in (["commit", "-qam", "changed"], ["push", "-q", "origin", "main"]):
    subprocess.run(["git", "-C", {str(project.seed)!r}, *args], check=True)""")
    said = project.start("run").communicate(timeout=120)[0]  # whether the run ends with it or the slice waits is left open
    assert "Traceback" not in said and "try 1 failed" in said and "too old" in said and len(project.lines()) == 1 and not workers(project)
    project.copilot(VERSION)
    project.act("build()")
    assert "try 2 starts" in project.run() and len(workers(project)) == 1


@pytest.mark.parametrize("text", [None, "{}", "not json", '{"lastLoggedInUser": {}}', '{"lastLoggedInUser": null}'])
def test_nobody_is_logged_in(project, text):
    """Without a name, Copilot would take whoever `gh` is logged in as."""
    project.account.unlink() if text is None else project.account.write_text(text)
    missing(project, "logged in", "Copilot")


def test_a_newer_one_is_taken_and_claude_code_is_needed_for_a_review_only(project):
    project.copilot("GitHub Copilot CLI 1.1.0.")
    (project.bin / "claude").unlink()
    path = f"{project.bin}:{Path(shutil.which('git')).parent}:/usr/bin:/bin"
    if shutil.which("claude", path=path):
        pytest.skip("Claude Code lies in a folder that is needed here")
    missing(project, "claude", PATH=path)
    project.plan({"servo.json": stand_ins.SERVO})
    assert json.loads(project.run("status", "--json", PATH=path))["missing"] == []
    project.run(PATH=path)
    assert len(workers(project)) == 1


# 7. It is said.
def test_it_is_said(project):
    said = project.run()
    assert re.search(rf"001-01: try 1 starts, with {re.escape(MODEL)}.*Copilot", said)
    assert "Copilot" in on_github(project) and MODEL in on_github(project)


# 8, 9. What a person calls and reads.
def test_bench_walls_has_the_option():
    done = subprocess.run([sys.executable, str(ROOT / "bench/walls/run.py"), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "--copilot" in done.stdout


@pytest.mark.parametrize("page", ["README.md", "docs/architecture.md", "skills/hopper/SKILL.md"])
def test_the_pages_say_it(page):
    text = (ROOT / page).read_text()
    assert '"worker": "copilot"' in text and "always Claude Code" not in text and "only Claude Code as the worker" not in text


def test_hopper_stays_small():
    lines = [x for path in (ROOT / "hopper").glob("*.py") for x in path.read_text().splitlines() if x.strip()]
    assert len(lines) <= 1850
