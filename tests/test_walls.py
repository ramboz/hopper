"""hopper/walls.py: how a worker starts. No model here; bench/walls/ shows that the walls hold."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from hopper import walls

PLAIN = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "PATH": os.environ["PATH"], "LANG": "C.UTF-8",
         "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@example.invalid",
         "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@example.invalid"}


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, env=PLAIN, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def temp():
    folder = Path(tempfile.mkdtemp(prefix="hop", dir="/tmp")).resolve()  # pytest's own is too long
    yield folder
    shutil.rmtree(folder)


@pytest.fixture
def clone(tmp_path):
    """A clone the way hopper has to make it: its own files, and no remote."""
    git("init", "-q", "project", cwd=tmp_path)
    git("commit", "-q", "--allow-empty", "-m", "x", cwd=tmp_path / "project")
    git("clone", "-q", "--no-hardlinks", "--template=", "project", "clone", cwd=tmp_path)
    git("remote", "remove", "origin", cwd=tmp_path / "clone")
    return (tmp_path / "clone").resolve()


@pytest.fixture(autouse=True)
def installed(monkeypatch):
    monkeypatch.setattr(walls.shutil, "which", lambda name: f"/somewhere/{name}")


def value(argv, flag):
    return argv[argv.index(flag) + 1]


def start(clone, temp, **more):
    argv, env = walls.command(clone, temp, "a-model", 1.5, **more)
    return argv, env, json.loads(value(argv, "--settings"))


def test_the_command_line(clone, temp):
    argv, _, _ = start(clone, temp)
    assert argv[:2] == ["/somewhere/claude", "-p"]
    assert {"--restricted", "--strict-mcp-config", "--no-session-persistence", "--no-chrome"} <= set(argv)
    assert value(argv, "--setting-sources") == ""
    assert value(argv, "--permission-mode") == "dontAsk"
    assert value(argv, "--model") == "a-model"
    assert value(argv, "--max-budget-usd") == "1.50"
    assert not {"WebFetch", "WebSearch", "Agent", "Monitor"} & set(value(argv, "--tools").split(","))
    assert not [a for a in argv if "dangerously" in a or "bypassPermissions" == a or a in ("--mcp-config", "--add-dir")]


def test_the_plugin_is_the_only_one_and_readable(clone, temp, tmp_path):
    plugin = (tmp_path / "plugin").resolve()
    argv, _, settings = start(clone, temp, plugin=plugin)
    assert argv.count("--plugin-dir") == 1 and value(argv, "--plugin-dir") == str(plugin)
    assert str(plugin) in settings["sandbox"]["filesystem"]["allowRead"]
    assert "--plugin-dir" not in start(clone, temp)[0]


def test_the_sandbox_is_on_with_no_way_around_it(clone, temp):
    sandbox = start(clone, temp)[2]["sandbox"]
    assert sandbox["enabled"] is True and sandbox["failIfUnavailable"] is True
    assert sandbox["allowUnsandboxedCommands"] is False and sandbox["excludedCommands"] == []
    assert sandbox["allowAppleEvents"] is False and sandbox["filesystem"]["disabled"] is False


def test_no_host_unless_listed(clone, temp):
    network = start(clone, temp)[2]["sandbox"]["network"]
    assert network["allowedDomains"] == [] and network["strictAllowlist"] is True
    assert not any(network[key] for key in ("allowUnixSockets", "allowAllUnixSockets", "allowLocalBinding", "allowMachLookup"))
    assert start(clone, temp, hosts=["pypi.org"])[2]["sandbox"]["network"]["allowedDomains"] == ["pypi.org"]


def test_files_are_open_only_in_the_clone_and_tmp(clone, temp):
    settings = start(clone, temp)[2]
    files, home = settings["sandbox"]["filesystem"], str(walls.owner_home())
    assert {home, "/Users", "/private/tmp", "/private/var/folders"} <= set(files["denyRead"])
    assert files["allowRead"] == [str(clone), str(temp / "tmp")]
    assert files["allowWrite"] == [str(temp / "tmp")]
    assert str(temp / "home") in files["denyWrite"]
    assert not [rule for rule in settings["permissions"]["allow"] if rule in ("Read", "Edit", "Write")]


@pytest.mark.parametrize("secret", [".ssh", ".config/gh", ".git-credentials", ".aws", "Library/Keychains"])
def test_logins_are_closed_by_name_too(clone, temp, secret):
    settings, path = start(clone, temp)[2], str(walls.owner_home() / secret)
    assert {"path": path, "mode": "deny"} in settings["sandbox"]["credentials"]["files"]
    assert f"Read(/{path}/**)" in settings["permissions"]["deny"]


@pytest.mark.parametrize("path", [".claude/**", ".mcp.json", ".git/config", ".git/hooks/**"])
def test_the_projects_set_up_is_closed(clone, temp, path):
    assert f"Edit(/{clone}/{path})" in start(clone, temp)[2]["permissions"]["deny"]


def test_file_rules_name_the_clone_in_full(clone, temp):
    """A rule like Edit(/**) from the command line matches nothing in the clone, and Write and Edit are dead."""
    rules = start(clone, temp)[2]["permissions"]
    assert rules["allow"] == ["Bash", "Skill", f"Read(/{clone}/**)", f"Edit(/{clone}/**)"]
    assert all(rule.split("(")[1].startswith("//") for rule in rules["deny"])


def test_nothing_of_the_owners_is_loaded(clone, temp):
    settings = start(clone, temp)[2]
    assert settings["autoMemoryEnabled"] is False and settings["syncClaudeAiPlugins"] is False
    assert settings["disableClaudeAiConnectors"] is True and settings["disableSkillShellExecution"] is True


def test_the_environment_is_not_inherited(clone, temp, monkeypatch):
    for name in ("GH_TOKEN", "SSH_AUTH_SOCK", "ANTHROPIC_API_KEY", "CLAUDE_CODE_ANYTHING", "NODE_OPTIONS"):
        monkeypatch.setenv(name, "planted")
    monkeypatch.setenv("PATH", f"{walls.owner_home()}/bin:relative::/usr/bin:/bin")
    env = start(clone, temp)[1]
    assert "planted" not in env.values()
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["HOME"] == str(temp / "home") and env["CLAUDE_CODE_TMPDIR"] == str(temp / "tmp")


def test_the_worker_can_commit_and_runs_no_hook(clone, temp):
    env = start(clone, temp)[1]
    env["PATH"] = os.environ["PATH"]
    (clone / ".git/hooks").mkdir()
    hook = clone / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "y"], cwd=clone, env=env, check=True)
    assert git("log", "-1", "--format=%an", cwd=clone).strip() == "hopper worker"


def test_only_the_keychain_is_linked_into_the_new_home(clone, temp):
    start(clone, temp)
    start(clone, temp)  # a second try uses the same folder
    assert [p.name for p in (temp / "home").iterdir()] == ["Library"]
    assert os.readlink(temp / "home/Library/Keychains") == str(walls.owner_home() / "Library/Keychains")


def test_a_clone_as_hopper_makes_it_is_fine(clone):
    walls.check_clone(clone)


@pytest.mark.parametrize("key, value", [
    ("remote.origin.url", "https://example.invalid/x"), ("credential.helper", "osxkeychain"), ("include.path", "/x"),
    ("core.hooksPath", "/x"), ("core.fsmonitor", "/x"), ("core.sshCommand", "/x"), ("filter.x.clean", "/x"),
    ("alias.st", "!x"), ("url.https://a/.insteadOf", "b")])
def test_a_clone_with_more_in_its_config_is_refused(clone, key, value):
    git("config", key, value, cwd=clone)
    with pytest.raises(walls.WallsError, match="git config sets"):
        walls.check_clone(clone)


def test_a_clone_with_a_hook_is_refused(clone):
    (clone / ".git/hooks").mkdir()
    (clone / ".git/hooks/pre-commit.sample").write_text("x")
    walls.check_clone(clone)
    (clone / ".git/hooks/post-commit").write_text("x")
    with pytest.raises(walls.WallsError, match="post-commit"):
        walls.check_clone(clone)


@pytest.mark.parametrize("name", ["config.worktree", "commondir", "objects/info/alternates"])
def test_a_clone_that_leans_on_another_repository_is_refused(clone, name):
    (clone / ".git" / name).write_text("x")
    with pytest.raises(walls.WallsError, match=name):
        walls.check_clone(clone)


def test_a_clone_that_shares_files_is_refused(clone, tmp_path):
    git("clone", "-q", "--local", "--template=", "project", "shared", cwd=tmp_path)
    git("remote", "remove", "origin", cwd=tmp_path / "shared")
    with pytest.raises(walls.WallsError, match="no-hardlinks"):
        walls.check_clone(tmp_path / "shared")


def test_a_linked_worktree_or_no_repository_is_refused(clone, tmp_path):
    git("worktree", "add", "-q", str(tmp_path / "tree"), cwd=clone)
    for folder in (tmp_path / "tree", tmp_path):
        with pytest.raises(walls.WallsError, match="not a folder"):
            walls.check_clone(folder)


def test_a_start_checks_the_clone(clone, temp):
    git("remote", "add", "origin", "x", cwd=clone)
    with pytest.raises(walls.WallsError, match="remote.origin"):
        start(clone, temp)


def test_folders_that_would_weaken_the_walls_are_refused(clone, temp, tmp_path):
    with pytest.raises(walls.WallsError, match="too long"):
        start(clone, temp / ("x" * 40))
    for inside in (clone / "t", clone, clone.parent):
        with pytest.raises(walls.WallsError, match="apart"):
            start(clone, inside)


def test_a_plugin_that_the_worker_could_change_is_refused(clone, temp):
    for plugin in (clone / "plugin", clone, temp / "tmp/plugin"):
        with pytest.raises(walls.WallsError, match="plugin"):
            start(clone, temp, plugin=plugin)


def test_a_path_that_is_also_a_pattern_is_refused(clone, temp):
    with pytest.raises(walls.WallsError, match="pattern"):
        start(clone.parent / "a[b]", temp)


def test_no_claude_no_worker(clone, temp, monkeypatch):
    monkeypatch.setattr(walls.shutil, "which", lambda name: None)
    with pytest.raises(walls.WallsError, match="not installed"):
        start(clone, temp)


# Folders with the owner's programs, from "tools" in hopper.json on main

@pytest.fixture
def home(tmp_path, monkeypatch):
    home = (tmp_path / "home").resolve()
    home.mkdir()
    monkeypatch.setattr(walls, "owner_home", lambda: home)
    return home


def programs(folder):
    (folder / "bin").mkdir(parents=True)
    return str(folder / "bin")


def test_a_tools_folder_can_be_read_and_not_written(clone, temp, home):
    programs(home / ".pyenv")
    files = start(clone, temp, tools=["~/.pyenv"])[2]["sandbox"]["filesystem"]
    assert str(home / ".pyenv") in files["allowRead"] and str(home / ".pyenv") in files["denyWrite"]
    assert str(home / ".pyenv") not in files["allowWrite"]


def test_programs_are_found_newest_first_and_before_the_systems(clone, temp, home, monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin")
    wanted = [programs(home / ".pyenv")]
    wanted += [programs(home / ".pyenv/versions" / name) for name in ("3.13.7", "3.9.19", "a-venv")]
    other = programs(home / "elsewhere/3.14")
    (home / ".pyenv/versions/3.14").symlink_to(home / "elsewhere/3.14")  # its target isn't open
    path = start(clone, temp, tools=["~/.pyenv"])[1]["PATH"].split(":")
    assert path == [*wanted, "/usr/bin"] and other not in path


@pytest.mark.parametrize("tool", ["~/.pyenv/versions/3.9.19", "~/.pyenv/versions/3.9.19/bin"])
def test_one_version_can_be_named(clone, temp, home, tool):
    first = programs(home / ".pyenv/versions/3.9.19")
    assert start(clone, temp, tools=[tool])[1]["PATH"].split(":")[0] == first


@pytest.mark.parametrize("tool", [
    "", "~", "~/", "/", "..", "~/..", "~/../home", ".pyenv", "~/missing", "~/a-file", "/usr/bin", "~/a[b]",
    "~/.ssh", "~/.ssh/deeper", "~/.config", "~/.config/anything", "~/.claude", "~/.claude/plugins", "~/Library",
    "~/Library/Python", "~/link-to-ssh", "~/link-to-home", "~/.local", "~/.local/share/uv", "~/.cargo", "~/dotfiles"])
def test_a_tools_folder_that_is_a_mistake_is_refused(clone, temp, home, tool):
    for name in (".ssh/deeper", ".config/anything", ".claude/plugins", "Library/Python", ".cargo/bin", "a[b]",
                 ".local/share/uv/credentials", "dotfiles"):
        (home / name).mkdir(parents=True)
    (home / "a-file").write_text("x")
    (home / "dotfiles/npmrc").write_text("x")
    (home / ".npmrc").symlink_to(home / "dotfiles/npmrc")  # a login that lies elsewhere
    (home / "link-to-ssh").symlink_to(home / ".ssh")
    (home / "link-to-home").symlink_to(home)
    with pytest.raises(walls.WallsError, match="tools"):
        start(clone, temp, tools=[tool])


def test_another_spelling_of_a_login_folder_is_refused(clone, temp, home):
    (home / ".ssh").mkdir()
    if not (home / ".SSH").exists():
        pytest.skip("this disk tells .SSH from .ssh")
    with pytest.raises(walls.WallsError, match="tools"):
        start(clone, temp, tools=["~/.SSH"])


def test_a_tools_folder_must_be_apart_from_the_clone(clone, temp, home):
    inside = home / "work/clone"
    shutil.copytree(clone, inside)
    (inside / "bin").mkdir()
    for tool in ("~/work", "~/work/clone", "~/work/clone/bin"):
        with pytest.raises(walls.WallsError, match="tools"):
            start(inside, temp, tools=[tool])
