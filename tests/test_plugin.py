"""Slice 010-01: which plugin hopper takes as jig, and what it says if there is none."""

import json

import pytest

from hopper import worker
from hopper.log import Stop

NONE = "the plugin jig, version 3 or later, is not installed in Claude Code, and $HOPPER_JIG names no folder with it"
NEEDS = ", and hopper needs jig, version 3 or later"


def plugin(folder, name, version):
    (folder / ".claude-plugin").mkdir(parents=True)
    about = {"name": name, **({} if version is None else {"version": version})}
    (folder / ".claude-plugin/plugin.json").write_text(json.dumps(about))
    return folder


def install(tmp_path, monkeypatch, *plugins, gone=()):
    """Claude Code's list, the first one updated first. Returns the folders."""
    monkeypatch.delenv("HOPPER_JIG", raising=False)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    listed, folders = {}, []
    for day, (name, version) in enumerate(plugins, 1):
        folders.append(tmp_path / f"cache/{day}")
        if day - 1 not in gone:
            plugin(folders[-1], name, version)
        entry = {"installPath": str(folders[-1]), "lastUpdated": f"2026-12-{day:02}T00:00:00.000Z"}
        listed.setdefault(f"{name}@somewhere", []).append(entry)
    (tmp_path / "config/plugins").mkdir(parents=True)
    (tmp_path / "config/plugins/installed_plugins.json").write_text(json.dumps({"plugins": listed}))
    return folders


def said():
    with pytest.raises(Stop) as stop:
        worker.find_plugin()
    return str(stop.value)


@pytest.mark.parametrize("name,version", [("jig", "3.0.0-beta.18"), ("jig", "3.0.0"), ("jig", "4.1.0"), ("jig", "10.0.0"),
                                          ("jig-lean", "3.0.0-beta.17"), ("jig-lean", None), ("jig-lean", "x")])
def test_taken(tmp_path, monkeypatch, name, version):
    monkeypatch.setenv("HOPPER_JIG", str(plugin(tmp_path / "p", name, version)))
    assert worker.find_plugin() == (tmp_path / "p").resolve()


@pytest.mark.parametrize("name,version,found", [
    ("jig", "2.18.1", "jig 2.18.1"), ("jig", "2.99.0", "jig 2.99.0"), ("jig", None, "jig"), ("jig", "", "jig"), ("jig", "x", "jig"),
    ("jig", "v3.0", "jig"), ("jig", "3", "jig"), ("jig", "3.x", "jig"), ("jig", 3, "jig"), ("jig-v3", "3.0.0-beta.16", "jig-v3 3.0.0-beta.16")])
def test_refused(tmp_path, monkeypatch, name, version, found):
    monkeypatch.setenv("HOPPER_JIG", str(plugin(tmp_path / "p", name, version)))
    assert said() == f"the plugin that was found is {found}{NEEDS}"


@pytest.mark.parametrize("plugins,gone,right", [
    ([("jig", "3.0.0"), ("jig", "2.18.1")], (), 0),
    ([("jig-lean", "3.0.0-beta.17"), ("jig", "3.0.0")], (), 1),
    ([("jig", "3.0.0"), ("jig-lean", "3.0.0-beta.17")], (), 1),
    ([("jig", "3.0.0"), ("jig", "3.0.1")], (1,), 0)])
def test_the_last_installed_one_that_fits(tmp_path, monkeypatch, plugins, gone, right):
    folders = install(tmp_path, monkeypatch, *plugins, gone=gone)
    assert worker.find_plugin() == folders[right].resolve()


@pytest.mark.parametrize("plugins,words", [
    ([], NONE),
    ([("jig-v3", "3.0.0"), ("jigsaw", "3.0.0")], NONE),
    ([("jig", "2.17.0"), ("jig", "2.18.1")], f"the plugin that was found is jig 2.18.1{NEEDS}")])
def test_none_installed_that_fits(tmp_path, monkeypatch, plugins, words):
    install(tmp_path, monkeypatch, *plugins)
    assert said() == words
