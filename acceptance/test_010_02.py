"""Slice 010-02: hopper finds servo in its plugin, and never the old servo."""

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NONE = "the command servo is not found, so install the plugin servo, version 1 or later, put `servo` in your PATH, or name it in $HOPPER_SERVO"
NEW = "1.0.0-beta.8"


@pytest.fixture
def bare(ready):
    """No servo in the PATH and none named. `ready.bin/servo` moves into the plugins that `install` makes."""
    ready.stand_in = (ready.bin / "servo").read_text()
    (ready.bin / "servo").unlink()
    folders = [x for x in ready.env["PATH"].split(":") if not shutil.which("servo", path=x)]  # this computer may have one too
    (ready.tmp / "git-only").mkdir()
    (ready.tmp / "git-only/git").symlink_to(shutil.which("git"))  # it may lie in the same folder as that servo
    ready.env.update(PATH=":".join([*folders, str(ready.tmp / "git-only")]), HOPPER_SERVO="", CLAUDE_CONFIG_DIR=str(ready.tmp / "my config"))
    install(ready)
    return ready


def program(world, path):
    """The stand-in for servo, which also notes that it was started from here."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n" + "import pathlib, sys\n"
                    f"with open({str(world.tmp / 'started')!r}, 'a') as f: print(__file__, sys.argv[1], file=f)\n"
                    f"__file__ = {str(world.bin / 'servo')!r}\n" + world.stand_in)
    path.chmod(0o755)
    return path


def install(world, *plugins):
    """Each is (name, version, what its bin/servo is: "ok", "not run" or None), the first one updated first. Returns the programs."""
    config, listed, programs = Path(world.env["CLAUDE_CONFIG_DIR"]), {}, []
    for day, (name, version, has) in enumerate(plugins, 1):
        folder = config / f"plugins/cache/{day}"
        (folder / ".claude-plugin").mkdir(parents=True)
        (folder / ".claude-plugin/plugin.json").write_text(json.dumps({"name": name, "version": version}))
        programs.append(folder / "bin/servo")
        if has:
            program(world, programs[-1]).chmod(0o755 if has == "ok" else 0o644)
        listed.setdefault(f"{name}@{name}", []).append({"installPath": str(folder), "lastUpdated": f"2026-12-{day:02}T00:00:00.000Z"})
    (config / "plugins").mkdir(parents=True, exist_ok=True)
    (config / "plugins/installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": listed}))
    return programs


def missing(world, **env):
    return json.loads(world.run("status", "--json", **env))["missing"]


def started(world):
    path = world.tmp / "started"
    return {tuple(x.rsplit(" ", 1)) for x in path.read_text().splitlines()} if path.exists() else set()


def used(world, path, **env):
    assert missing(world, **env) == [] and not started(world)  # 5: `status` starts none
    assert "001-01: waiting for the owner" in world.run(**env)
    assert started(world) == {(str(path), "check"), (str(path), "review")}


def refused(world, words, **env):
    assert missing(world, **env) == [words]
    assert f"hopper stops: {words}" in world.run(code=2, **env)
    assert not world.claims and not world.lines() and not world.github["pulls"] and not started(world)


# 1.
def test_the_plugin_is_used_for_the_check_and_the_review(bare):
    path, = install(bare, ("servo", NEW, "ok"))
    assert " " in str(path)
    used(bare, path)


def test_the_command_in_the_path_comes_first(bare):
    install(bare, ("servo", NEW, "ok"))
    used(bare, program(bare, bare.bin / "servo"))


def test_what_is_named_comes_before_both(bare):
    install(bare, ("servo", NEW, "ok"))
    program(bare, bare.bin / "servo")
    path = program(bare, bare.tmp / "mine/my-servo")
    used(bare, path, HOPPER_SERVO=str(path))


# 2.
@pytest.mark.parametrize("version", [NEW, "1.0.0", "2.0.0", "12.0.1"])
def test_versions_that_fit(bare, version):
    path, = install(bare, ("servo", version, "ok"))
    used(bare, path)


@pytest.mark.parametrize("plugin", [
    ("servo", NEW, None), ("servo", NEW, "not run"), ("servo", "0.14.1", "ok"), ("servo", "x", "ok"), ("servo", None, "ok"), ("servo-v1", "1.0.0-beta.5", "ok")])
def test_plugins_that_are_passed_over(bare, plugin):
    install(bare, plugin)
    refused(bare, NONE)


@pytest.mark.parametrize("later", [("servo", "0.14.1", "ok"), ("servo", "1.0.0", None), ("servo-v1", "1.0.0-beta.5", "ok")])
def test_one_that_is_passed_over_hides_no_other(bare, later):
    path, _ = install(bare, ("servo", NEW, "ok"), later)
    used(bare, path)


def test_the_last_one_of_several(bare):
    _, path = install(bare, ("servo", "1.0.0", "ok"), ("servo", NEW, "ok"))
    used(bare, path)


# 3.
def test_a_named_command_that_is_not_there(bare):
    install(bare, ("servo", NEW, "ok"))
    said, = missing(bare, HOPPER_SERVO="/no/servo")
    assert "the command /no/servo is not found" in said and "$HOPPER_SERVO" in said
    refused(bare, said, HOPPER_SERVO="/no/servo")


# 4.
@pytest.mark.parametrize("name", ["", "   "])
def test_there_is_none(bare, name):
    refused(bare, NONE, HOPPER_SERVO=name)


# 6.
def test_the_pages():
    for page in ("README.md", "skills/hopper/SKILL.md", "skills/setup/SKILL.md"):
        text = " ".join((ROOT / page).read_text().split())
        assert "the plugin `servo`" in text and "`PATH`" in text, page
    step = " ".join((ROOT / "skills/setup/SKILL.md").read_text().split("\n## 1. ")[1].split("\n## ")[0].split())
    assert "the plugin `servo`" in step and "`servo-v1`" in step and "old servo" in step
