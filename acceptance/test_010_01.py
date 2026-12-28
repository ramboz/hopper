"""Slice 010-01: hopper finds jig under its plain name, and never jig 2."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NONE = "the plugin jig, version 3 or later, is not installed in Claude Code, and $HOPPER_JIG names no folder with it"
NEEDS = "and hopper needs jig, version 3 or later"
TAKEN = [("jig", "3.0.0-beta.18"), ("jig", "3.0.0"), ("jig", "4.1.0"), ("jig", "10.0.0"), ("jig-lean", "3.0.0-beta.17"), ("jig-lean", None)]
REFUSED = [("jig", "2.18.1"), ("jig", "2.99.0"), ("jig", None), ("jig", ""), ("jig", "x"), ("jig", 3), ("jig-v3", "3.0.0-beta.16")]


def plugin(folder, name, version):
    (folder / ".claude-plugin").mkdir(parents=True)
    about = {"name": name, **({} if version is None else {"version": version})}
    (folder / ".claude-plugin/plugin.json").write_text(json.dumps(about))
    return folder


def install(world, *plugins, gone=(), settings=None):
    """Claude Code's list of plugins, the first one updated first. Returns the environment for hopper, and the folders."""
    config = world.tmp / "config"
    listed, folders = {}, []
    for day, (name, version) in enumerate(plugins, 1):
        folder = config / f"plugins/cache/{day}"
        folders.append(folder)
        if day - 1 not in gone:
            plugin(folder, name, version)
        entry = {"scope": "local", "projectPath": "/some/other/project", "installPath": str(folder), "version": "9.9.9",
                 "lastUpdated": f"2026-12-{day:02}T00:00:00.000Z"}
        listed.setdefault(f"{name}@{name}", []).append(entry)
    (config / "plugins").mkdir(parents=True, exist_ok=True)
    (config / "plugins/installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": listed}))
    (config / "settings.json").write_text(json.dumps(settings or {}))
    return {"HOPPER_JIG": "", "CLAUDE_CONFIG_DIR": str(config)}, folders


def missing(world, **env):
    return json.loads(world.run("status", "--json", **env))["missing"]


def taken(world, folder, **env):
    """The run goes through, and the worker got this folder."""
    assert missing(world, **env) == []
    assert "001-01: waiting for the owner" in world.run(**env)
    argv = json.dumps(world.lines()[-1])
    assert str(folder.resolve()) in argv or str(folder) in argv


def refused(world, words, **env):
    assert missing(world, **env) == [words]
    assert f"hopper stops: {words}" in world.run(code=2, **env)
    assert not world.claims and not world.lines() and not world.github["pulls"]


def found(name, version):
    known = isinstance(version, str) and version[:1].isdigit()
    return f"the plugin that was found is {name}{f' {version}' * known}, {NEEDS}"


# 1.
@pytest.mark.parametrize("name,version", TAKEN)
def test_a_folder_that_is_taken(ready, name, version):
    folder = plugin(ready.tmp / "named", name, version)
    taken(ready, folder, HOPPER_JIG=str(folder))


@pytest.mark.parametrize("name,version", TAKEN)
def test_an_installed_one_that_is_taken(ready, name, version):
    env, (folder,) = install(ready, (name, version))
    taken(ready, folder, **env)


# 1 and 3.
@pytest.mark.parametrize("name,version", REFUSED)
def test_a_folder_that_is_refused(ready, name, version):
    folder = plugin(ready.tmp / "named", name, version)
    said, = missing(ready, HOPPER_JIG=str(folder))
    assert said.startswith(f"the plugin that was found is {name}") and said.endswith(NEEDS)
    if version in ("2.18.1", "2.99.0", "3.0.0-beta.16", None):
        assert said == found(name, version)
    refused(ready, said, HOPPER_JIG=str(folder))


@pytest.mark.parametrize("version", ["2.18.1", None])
def test_an_installed_jig_2_is_refused(ready, version):
    env, _ = install(ready, ("jig", version))
    refused(ready, found("jig", version), **env)


def test_of_several_that_are_too_old_the_last_is_named(ready):
    env, _ = install(ready, ("jig", "2.17.0"), ("jig", "2.18.1"))
    refused(ready, found("jig", "2.18.1"), **env)


# 2.
@pytest.mark.parametrize("plugins,right", [
    ([("jig", "3.0.0-beta.18"), ("jig", "2.18.1")], 0),
    ([("jig-lean", "3.0.0-beta.17"), ("jig", "2.18.1")], 0),
    ([("jig-lean", "3.0.0-beta.17"), ("jig", "3.0.0-beta.18")], 1),
    ([("jig", "3.0.0-beta.18"), ("jig-lean", "3.0.0-beta.17")], 1),
    ([("jig", "3.0.0-beta.18"), ("jig", "3.0.0-beta.19"), ("jig-v3", "3.0.0-beta.16")], 1)])
def test_the_last_one_among_those_that_fit(ready, plugins, right):
    env, folders = install(ready, *plugins)
    taken(ready, folders[right], **env)


def test_an_entry_whose_folder_is_gone_changes_nothing(ready):
    env, folders = install(ready, ("jig", "3.0.0-beta.18"), ("jig", "3.0.0-beta.19"), gone=[1])
    taken(ready, folders[0], **env)


# 3.
def test_nothing_is_installed(ready):
    env, _ = install(ready)
    refused(ready, NONE, **env)


def test_only_others_are_installed(ready):
    env, _ = install(ready, ("jig-v3", "3.0.0-beta.16"), ("jigsaw", "3.0.0"))
    refused(ready, NONE, **env)


def test_the_folder_has_no_plugin(ready):
    (ready.tmp / "empty").mkdir()
    refused(ready, NONE, HOPPER_JIG=str(ready.tmp / "empty"))
    refused(ready, NONE, HOPPER_JIG="/no/jig")


# 4.
def test_one_that_is_turned_off_is_found(ready):
    env, (folder,) = install(ready, ("jig", "3.0.0-beta.18"), settings={"enabledPlugins": {"jig@jig": False}})
    taken(ready, folder, **env)


# 5.
def test_the_pages():
    for page in ("README.md", "skills/hopper/SKILL.md", "skills/setup/SKILL.md"):
        text = " ".join((ROOT / page).read_text().split())
        assert "`jig`, version 3 or later" in text and "`jig-lean`" in text, page
    step = " ".join((ROOT / "skills/setup/SKILL.md").read_text().split("\n## 1. ")[1].split("\n## ")[0].split())
    assert "jig 2" in step and "`jig-v3`" in step and "marketplace" in step
