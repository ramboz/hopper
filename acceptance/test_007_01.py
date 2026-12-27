"""Slice 007-01: what is missing is said before anything is claimed."""

import ast
import json
import shutil
import subprocess
import sys

import pytest
from stand_ins import QUICK, ROOT, git


# A Claude Code that never ends: what waits for its version runs out of time at once, or ends hopper if it would wait for more than a minute.
HANGS = """import os, subprocess
wait = subprocess.Popen.communicate
def communicate(self, input=None, timeout=None):
    if "--version" not in self.args:
        return wait(self, input, timeout)
    if timeout is None or timeout > 60:
        os._exit(9)
    raise subprocess.TimeoutExpired(self.args, timeout)
subprocess.Popen.communicate = communicate
"""


def without(world, name):
    """The PATH, without the folders that have this command. git stays, as on Ubuntu it lies in the same folder as gh."""
    (world.bin / name).unlink()
    (world.tmp / "git-only").mkdir()
    (world.tmp / "git-only/git").symlink_to(shutil.which("git"))
    folders = [x for x in world.env["PATH"].split(":") if not shutil.which(name, path=x)]
    return {"PATH": ":".join([*folders, str(world.tmp / "git-only")])}


def refused(world, *words, **env):
    """`run` and `status` say it in the same words, and nothing has happened."""
    trace = world.tmp / "setup-ran"
    world.setting(setup=f"touch {trace}")
    before = (world.claims, world.github["pulls"], world.lines())
    for args in (["run"], ["run", "--all"]):
        out = world.run(*args, code=2, **env)
        said = out.split("hopper stops: ")[1].strip().splitlines()[0]
        assert all(word in said for word in words), out
    assert (world.claims, world.github["pulls"], world.lines()) == before
    assert not trace.exists() and not world.events("claim", "start")
    log = world.log
    out = world.run("status", **env)
    assert said in out.splitlines() and "next slice: 001-01, A discount" in out and "used today: $0.00" in out
    data = json.loads(world.run("status", "--json", **env))
    assert data["missing"] == [said] and data["next"] == "001-01"
    assert world.log == log and (world.claims, world.github["pulls"], world.lines()) == before
    return said


# 1. A command that isn't there.
def test_without_claude(ready):
    refused(ready, "the command claude is not found", **without(ready, "claude"))


@pytest.mark.parametrize("name,named", [("/no/gh", "/no/gh"), ("no-such-gh", "no-such-gh"), ("/no/gh --an-option", "/no/gh")])
def test_without_gh(ready, name, named):
    refused(ready, f"the command {named} is not found", HOPPER_GH=name)


@pytest.mark.parametrize("name", ["", "   "])
def test_without_gh_by_its_usual_name(ready, name):
    refused(ready, "the command gh is not found", HOPPER_GH=name, **without(ready, "gh"))


@pytest.mark.parametrize("name", ["gh 'x", '"'])
def test_a_name_for_gh_that_cannot_be_read(ready, name):
    refused(ready, "$HOPPER_GH can't be read: ", HOPPER_GH=name)


@pytest.mark.parametrize("name", ["gh 'x", "/no/gh"])
def test_the_status_of_a_claim_without_gh(ready, name):
    ready.run()
    row = json.loads(ready.run("status", "--json"))["slices"][0]
    data = json.loads(ready.run("status", "--json", HOPPER_GH=name))
    now, = data["slices"]
    changed = {key for key in row if now[key] != row[key]}  # without gh nobody knows the other checks: slice 06
    assert row["state"] == "waiting for the owner" and changed <= {"reason", "next"} and len(data["missing"]) == 1
    assert "001-01: waiting for the owner" in ready.run("status", HOPPER_GH=name)


def test_each_thing_that_is_missing_is_named(ready):
    env = {**without(ready, "claude"), "TEST_PLATFORM": "linux", "HOPPER_GH": "/no/gh", "HOPPER_SERVO": "/no/servo", "HOPPER_JIG": "/no/jig"}
    missing = json.loads(ready.run("status", "--json", **env))["missing"]
    out = ready.run("status", **env).splitlines()
    assert len(missing) == 5 and [x for x in out if x in missing] == missing
    for words, said in zip(("macOS", "jig-lean", "/no/servo", "/no/gh", "command claude"), missing):
        assert words in said
    for args in (["run"], ["run", "--all"]):  # they stop with the first, and name no other
        out = ready.run(*args, code=2, **env)
        assert missing[0] in out and not any(x in out for x in missing[1:])


# 2. A Claude Code that is too old.
@pytest.mark.parametrize("version", ["2.1.325", "2.1.99", "1.9.400"])
def test_a_claude_code_that_is_too_old(ready, version):
    ready.version(f"{version} (Claude Code)")
    refused(ready, version, "is too old", "2.1.326", str(ready.bin / "claude"))


@pytest.mark.parametrize("text", ["2.1.326 (Claude Code)", "2.1.1000 (Claude Code)", "2.2.0 (Claude Code)", "3.0.0", "2.1.340-beta.1 (Claude Code)"])
def test_a_claude_code_that_is_new_enough(ready, text):
    ready.version(text)
    assert json.loads(ready.run("status", "--json"))["missing"] == []
    assert "001-01: waiting for the owner" in ready.run()


def test_also_a_slice_that_was_left_unfinished_does_not_go_on(ready):
    ready.act("os.kill(os.getppid(), 9); sys.exit()")
    ready.start("run").communicate(timeout=60)
    ready.act("build()")
    assert len(ready.lines()) == 1 and ready.claims == ["hopper/001-01"]
    ready.version("2.1.325 (Claude Code)")
    assert "is too old" in ready.run(code=2) and len(ready.lines()) == 1
    ready.version("2.1.339 (Claude Code)")
    assert "001-01: waiting for the owner" in ready.run() and len(ready.lines()) == 2


# 3. A version that can't be read.
@pytest.mark.parametrize("text,code", [("", 0), ("2.1", 0), ("Claude Code 2.1.339", 0), ("2.1.339 (Claude Code)", 1), ("what?", 0)])
def test_a_version_that_cannot_be_read(ready, text, code):
    ready.version(text, code)
    refused(ready, "the version of Claude Code can't be read")


def test_a_claude_code_that_never_ends(ready):
    for args, code in ((["run"], 2), (["status"], 0)):
        done = subprocess.run([sys.executable, "-c", HANGS + QUICK, *args], cwd=ready.work, env=ready.env, capture_output=True, text=True)
        out = done.stdout + done.stderr
        assert done.returncode == code and "the version of Claude Code can't be read" in out and "Traceback" not in out, out
    assert not ready.claims and not ready.lines()


# 4. Another system.
@pytest.mark.parametrize("system", ["linux", "freebsd14"])
def test_another_system_than_macos(ready, system):
    refused(ready, "macOS", TEST_PLATFORM=system)


# 5. Another plugin.
def test_another_plugin_than_jig_lean(ready):
    (ready.plugin / ".claude-plugin/plugin.json").write_text('{"name": "jig-v3", "version": "3.0.0"}')
    refused(ready, "jig-v3", "jig-lean")


@pytest.mark.parametrize("text", ["{", "[]", "{}", ""])
def test_a_plugin_without_a_name(ready, text):
    (ready.plugin / ".claude-plugin/plugin.json").write_text(text)
    refused(ready, "the plugin jig-lean is not installed in Claude Code, and $HOPPER_JIG names no folder with it")


def test_the_name_of_the_plugin_stands_in_one_place():
    """It may be renamed later. Docstrings and comments don't count."""
    found = []
    for path in sorted((ROOT / "hopper").glob("*.py")):
        tree = ast.parse(path.read_text())
        about = [node.body[0].value for node in ast.walk(tree) if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(node)]
        found += [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and "jig-lean" in str(node.value) and node not in about]
    assert found == ["jig-lean"]


# 6. All is there.
def test_with_all_in_place_nothing_else_changes(ready):
    ready.servo("(here / 'servo-ran').touch()")
    before = (ready.claims, git("status", "--porcelain", cwd=ready.work))
    out = ready.run("status")
    assert out.splitlines() == ["next slice: 001-01, A discount", "used today: $0.00 of $10.00"]
    assert json.loads(ready.run("status", "--json"))["missing"] == []
    assert (ready.claims, git("status", "--porcelain", cwd=ready.work)) == before
    assert not ready.lines() and not ready.github["calls"] and not (ready.bin / "servo-ran").exists()
    assert "001-01: waiting for the owner" in ready.run() and len(ready.lines()) == 1
