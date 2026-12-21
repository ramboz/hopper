"""Slice 001-05: compare the worker's jig and servo with the repo's pins."""

import json
import sys
from pathlib import Path

import pytest

from conftest import git
from test_run import CAPS, claims, launches, records, run_pass

from hopper import versions

JIG, SERVO = "jig-v3@jig-v3", "servo-v1@servo-v1"


def pin(w, settings=None, **refs):
    """Commit .claude/settings.json to the remote's default branch only (not the clone),
    pinning each marketplace in refs (`jig-v3="v3.0.0-beta.13"`) and turning its plugin on."""
    if settings is None:
        settings = {"enabledPlugins": {f"{m.replace('_', '-')}@{m.replace('_', '-')}": True
                                       for m in refs},
                    "extraKnownMarketplaces": {
                        m.replace("_", "-"): {"source": {"source": "github", "repo": "o/r",
                                                         **({"ref": ref} if ref else {})}}
                        for m, ref in refs.items()}}
    path = Path(w.repo.seed) / ".claude" / "settings.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(settings if isinstance(settings, str) else json.dumps(settings))
    git("add", ".claude/settings.json", cwd=w.repo.seed)
    git("commit", "-qm", "pin", cwd=w.repo.seed)
    git("push", "-q", "origin", "main", cwd=w.repo.seed)


def installed(w, host, *versions_, scope="user", **extra):
    """The host has jig-v3 and servo-v1 at these versions."""
    entries = []
    for pid, version in zip((JIG, SERVO), versions_):
        name, market = pid.split("@")
        if host == "claude":
            entries.append({"id": pid, "version": version, "scope": scope, "enabled": True,
                            **extra})
        else:
            entries.append({"name": name, "marketplace": market, "version": version,
                            "enabled": True, "source": "installed"})
    w.servo.plugins(host, entries)
    return entries


def pinned(w):
    pin(w, jig_v3="v3.0.0-beta.13", servo_v1="v1.0.0-beta.4")


def about_versions(rec):
    """The reasons this slice adds (001-04 adds its own about publishing)."""
    return [r for r in rec["reasons"] if "pins" in r or "not compared" in r]


def launched(w):
    return len(w.servo.hosts()) == 1 and records(w)[-1]["outcome"] == "launched"


# AC 1: a differing version refuses the pass before servo, the claim and the launch.
@pytest.mark.parametrize("host", ["claude", "copilot"])
def test_a_differing_version_refuses_the_pass(world, host):
    world.ready("001-01")
    pinned(world)
    installed(world, host, "3.0.0-beta.12", "1.0.0-beta.4")
    r = run_pass(world, host=host, caps=CAPS[host])
    assert r.returncode == 2, r
    assert world.servo.calls() == [] and claims(world) == [] and world.servo.hosts() == []
    (rec,) = records(world)
    assert rec["outcome"] == "launch-refused" and rec["slice"] is None
    (reason,) = rec["reasons"]
    for word in ("jig-v3@jig-v3", "3.0.0-beta.12", "v3.0.0-beta.13", host):
        assert word in reason
    assert reason in r.stderr


def test_each_differing_plugin_is_a_reason(world):
    world.ready("001-01")
    pinned(world)
    installed(world, "claude", "3.0.0-beta.12", "1.0.0-beta.3")
    r = run_pass(world)
    assert r.returncode == 2, r
    reasons = records(world)[0]["reasons"]
    assert len(reasons) == 2
    assert "jig-v3@jig-v3" in reasons[0] and "servo-v1@servo-v1" in reasons[1]


# AC 2: the pin's leading v does not count.
@pytest.mark.parametrize("host", ["claude", "copilot"])
def test_matching_versions_launch(world, host):
    world.ready("001-01")
    pinned(world)
    installed(world, host, "3.0.0-beta.13", "1.0.0-beta.4")
    r = run_pass(world, host=host, caps=CAPS[host])
    assert r.returncode == 0, r
    assert launched(world) and about_versions(records(world)[-1]) == []


# AC 3: Claude Code installs made for another folder are ignored; any that could apply
# must match; a version read from a folder is the one compared.
def test_an_install_for_another_folder_changes_nothing(world):
    world.ready("001-01")
    pinned(world)
    entries = installed(world, "claude", "3.0.0-beta.13", "1.0.0-beta.4")
    entries.append({"id": JIG, "version": "3.0.0-beta.1", "scope": "project",
                    "projectPath": str(world.repo.tmp / "elsewhere")})
    world.servo.plugins("claude", entries)
    assert run_pass(world).returncode == 0
    assert launched(world)


@pytest.mark.parametrize("scope", ["project", "local"])
def test_an_install_for_this_clone_that_differs_refuses(world, scope):
    world.ready("001-01")
    pinned(world)
    entries = installed(world, "claude", "3.0.0-beta.13", "1.0.0-beta.4")
    top = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    entries.append({"id": JIG, "version": "3.0.0-beta.12", "scope": scope, "projectPath": top})
    world.servo.plugins("claude", entries)
    r = run_pass(world)
    assert r.returncode == 2, r
    assert "3.0.0-beta.12" in records(world)[0]["reasons"][0]


def test_without_a_user_install_the_clones_own_is_compared(world):
    world.ready("001-01")
    pinned(world)
    top = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    installed(world, "claude", "3.0.0-beta.13", "1.0.0-beta.4", scope="project",
              projectPath=top)
    assert run_pass(world).returncode == 0
    assert launched(world)


def test_the_folder_version_is_the_one_compared(world):
    world.ready("001-01")
    pinned(world)
    installed(world, "claude", "3.0.0-beta.13", "1.0.0-beta.4", folderVersion="3.0.0-beta.9")
    r = run_pass(world)
    assert r.returncode == 2, r
    assert "3.0.0-beta.9" in records(world)[0]["reasons"][0]


# AC 4: a pinned plugin the host does not have.
@pytest.mark.parametrize("host", ["claude", "copilot"])
def test_a_pinned_plugin_not_installed_refuses(world, host):
    world.ready("001-01")
    pinned(world)
    installed(world, host, "3.0.0-beta.13")
    r = run_pass(world, host=host, caps=CAPS[host])
    assert r.returncode == 2, r
    (reason,) = records(world)[0]["reasons"]
    assert "servo-v1@servo-v1" in reason and "not installed" in reason
    assert world.servo.calls() == []


# AC 5: nothing pinned -> go on, say so once, record nothing.
@pytest.mark.parametrize("settings", [
    None,
    {"enabledPlugins": {JIG: True}},
    {"enabledPlugins": {JIG: True},
     "extraKnownMarketplaces": {"jig-v3": {"source": {"source": "github", "repo": "o/r"}}}},
    {"enabledPlugins": {JIG: False},
     "extraKnownMarketplaces": {"jig-v3": {"source": {"repo": "o/r", "ref": "v9.9.9"}}}},
    {"enabledPlugins": {"tool@tool": True},
     "extraKnownMarketplaces": {"tool": {"source": {"repo": "o/r", "ref": "v9.9.9"}}}},
])
def test_nothing_pinned_goes_on(world, settings):
    world.ready("001-01")
    if settings is not None:
        pin(world, settings)
    installed(world, "claude", "3.0.0-beta.1", "1.0.0-beta.1")
    r = run_pass(world)
    assert r.returncode == 0, r
    assert launched(world) and about_versions(records(world)[-1]) == []
    assert r.stderr.count("versions not compared") == 1


def test_the_pin_is_read_from_the_remote_default_branch(world):
    world.ready("001-01")
    pinned(world)
    installed(world, "claude", "3.0.0-beta.12", "1.0.0-beta.4")
    # The clone's own copy, never pushed, pins what is installed: it does not count.
    local = Path(world.repo.work) / ".claude"
    local.mkdir()
    (local / "settings.json").write_text(json.dumps({
        "enabledPlugins": {JIG: True},
        "extraKnownMarketplaces": {"jig-v3": {"source": {"ref": "v3.0.0-beta.12"}}}}))
    assert run_pass(world).returncode == 2


# AC 6: cannot compare -> go on and warn, on stderr and in reasons.
@pytest.mark.parametrize("case", ["bad-json", "ref-not-a-version", "list-fails",
                                  "list-garbage", "list-not-a-list"])
def test_versions_that_cannot_be_compared_warn_and_go_on(world, case):
    world.ready("001-01")
    if case == "bad-json":
        pin(world, "{not json")
    elif case == "ref-not-a-version":
        pin(world, jig_v3="main")
    else:
        pinned(world)
    installed(world, "claude", "3.0.0-beta.1", "1.0.0-beta.4")
    if case == "list-fails":
        world.servo.plugins("claude", exit=1)
    elif case == "list-garbage":
        world.servo.plugins("claude", raw="Installed plugins:\n  * jig-v3")
    elif case == "list-not-a-list":
        world.servo.plugins("claude", raw='{"plugins": []}')
    r = run_pass(world)
    assert r.returncode == 0, r
    assert launched(world)
    (reason,) = about_versions(records(world)[-1])
    assert "not compared" in reason and reason in r.stderr


def test_a_missing_or_slow_host_cannot_compare(tmp_path):
    missing = versions.listing(["no-such-host-cli-hopper"], {"PATH": str(tmp_path)},
                               str(tmp_path))
    assert missing[0] is None and "no-such-host-cli-hopper" in missing[1]
    slow = versions.listing([sys.executable, "-c", "import time; time.sleep(5)"], {},
                            str(tmp_path), timeout=0.5)
    assert slow[0] is None and "0.5" in slow[1]


# AC 7: once per pass, only with a ready slice, never for Codex; changes nothing.
def test_compared_once_in_the_workers_environment(world):
    world.ready("001-01", "001-02")
    world.servo.configure(**{"001-01": {"refuse": "unapproved_ready"}})
    pinned(world)
    installed(world, "claude", "3.0.0-beta.13", "1.0.0-beta.4")
    tracked = git("status", "--porcelain", cwd=world.repo.work)
    r = run_pass(world, env={"MADE_UP_SECRET": "x"})
    assert r.returncode == 0, r
    (call,) = world.servo.plugin_calls()
    assert call["argv"] == ["plugin", "list", "--json"] and call["host"] == "claude"
    top = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    assert Path(call["cwd"]).resolve() == Path(top).resolve()
    assert "MADE_UP_SECRET" not in call["names"]
    assert len(launches(world)) == 2
    status = git("status", "--porcelain", cwd=world.repo.work)
    assert status.replace("?? .hopper/\n", "").replace("?? .hopper/", "") == tracked


def test_not_compared_when_nothing_is_ready(world):
    world.jig.set('{"version": 1, "specs": []}')
    pinned(world)
    assert run_pass(world).returncode == 0
    assert world.servo.plugin_calls() == []


def test_not_compared_for_codex(world):
    world.ready("001-01")
    pinned(world)
    run_pass(world, host="codex", caps=())
    assert world.servo.plugin_calls() == []
