"""The walls around a worker: how `claude -p` starts, what it may reach, and a look at its clone first.

Everything is passed on the command line, so nothing in the clone can change it. bench/walls/ proves it.
"""

import json
import os
import pwd
import re
import shutil
import subprocess
from pathlib import Path

TOOLS = ["Bash", "Read", "Edit", "Write", "Glob", "Grep", "Skill"]
# All of the owner's home is closed. These are closed by name too, in case that rule ever changes.
SECRETS = [".ssh", ".aws", ".azure", ".gnupg", ".kube", ".docker", ".okta", ".vault-token", ".terraform.d",
           ".terraformrc", ".netrc", ".npmrc", ".pypirc", ".gitconfig", ".git-credentials", ".config/git",
           ".config/gh", ".config/gcloud", ".claude.json", ".claude/.credentials.json", ".claude/settings.json",
           ".codex", ".copilot", ".cargo/credentials.toml", ".local/share/uv/credentials", ".local/share/keyrings",
           ".password-store", "Library/Keychains"]
# Closed to commands: homes, other disks, and the temporary files of other programs.
CLOSED = ["/Users", "/home", "/root", "/Volumes", "/mnt", "/media", "/srv", "/tmp", "/private/tmp", "/var/tmp",
          "/private/var/tmp", "/private/var/folders"]
# Claude Code gives commands /tmp/claude-<uid>, which all its sessions share, when its own folder has a longer path.
LONGEST_TMP = 32
# Claude Code runs git outside the sandbox, so no repository that the worker makes may name a program to run.
GIT_CONFIG = {"core.hooksPath": "/dev/null", "core.fsmonitor": "false", "core.excludesFile": "/dev/null",
              "core.attributesFile": "/dev/null"}
PLAIN_CONFIG = {f"core.{key}" for key in ("repositoryformatversion", "filemode", "bare", "logallrefupdates",
                                          "ignorecase", "precomposeunicode", "symlinks")}


class WallsError(Exception):
    """The worker must not start."""


def owner_home():
    return Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()


def tool_folder(text):
    """Resolve an entry of `tools`, such as ~/.pyenv. Raise WallsError if it could open more than programs."""
    home = owner_home()

    def ids(path):  # not by name: a disk may take .SSH for .ssh, and a login may be a link to elsewhere
        return {os.stat(p)[1:3] for q in (path, path.resolve()) for p in (q, *q.parents) if p.exists()}

    folder = (home / text[2:] if text.startswith("~/") else Path(text)).resolve()
    if home not in folder.parents or not folder.is_dir() or set("*?[]:") & set(str(folder)):
        raise WallsError(f"tools: {text!r} is not a folder below the home folder")
    for name in [*SECRETS, ".config", ".claude", "Library"]:
        login = home / name
        if os.stat(folder)[1:3] in ids(login) or (login.exists() and os.stat(login)[1:3] in ids(folder)):
            raise WallsError(f"tools: {text!r} has or is in ~/{name}, so name a folder that holds only programs")
    return folder


def programs(tools):
    """The `bin` folders in the tool folders, up to two levels down, the newest version first."""
    def newest(path):
        return [int(n) for n in re.findall(r"\d+", str(path))]

    for tool in tools:
        found = [tool] if tool.name == "bin" else []
        for pattern in ("bin", "*/bin", "*/*/bin"):
            found += sorted(tool.glob(pattern), key=newest, reverse=True)
        yield from (str(p) for p in found if tool in (p.resolve(), *p.resolve().parents))


def settings(clone, temp, hosts=(), plugin=None, tools=(), local_servers=False):
    """Claude Code's settings for one worker. Paths must be resolved already."""
    home = owner_home()
    secrets = [str(home / name) for name in SECRETS]
    tools = [str(tool) for tool in tools]
    readable = [str(clone), str(temp / "tmp"), *tools] + ([str(plugin)] if plugin else [])
    return {
        "permissions": {
            "defaultMode": "dontAsk",
            "disableBypassPermissionsMode": "disable",
            # --restricted holds the file tools to the clone already. The same key for reads isn't set, as it refuses
            # every command that names a path like /dev/null or /etc/hosts; `denyRead` below closes what matters.
            "blockWritesOutsideWorkingDirectories": True,
            # Paths are absolute, with one more slash: from the command line, /** wouldn't mean the clone.
            "allow": ["Bash", "Skill", f"Read(/{clone}/**)", f"Edit(/{clone}/**)"],
            # Claude Code gives these to the sandbox too.
            "deny": [f"Read(/{path}{end})" for path in secrets for end in ("", "/**")]
            + [f"Edit(/{clone}/{path})" for path in (".claude/**", ".mcp.json", ".git/config", ".git/hooks/**")],
        },
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "excludedCommands": [],
            "allowAppleEvents": False,
            "enableWeakerNetworkIsolation": False,
            "filesystem": {
                "disabled": False,
                "allowWrite": [str(temp / "tmp")],
                "denyWrite": [str(temp / "home"), "/private/tmp/claude", *tools],
                "denyRead": [str(home)] + CLOSED,
                "allowRead": readable,
            },
            "network": {
                "allowedDomains": list(hosts),
                "strictAllowlist": True,
                "allowUnixSockets": [],
                "allowAllUnixSockets": False,
                "allowLocalBinding": local_servers,  # opens all that listens on this computer
                "allowMachLookup": [],
            },
            "credentials": {"files": [{"path": path, "mode": "deny"} for path in secrets]},
        },
        "autoMemoryEnabled": False,
        "disableBundledSkills": True,
        "disableClaudeAiConnectors": True,
        "disableSkillShellExecution": True,  # it would run outside the sandbox
        "syncClaudeAiPlugins": False,
    }


def environment(temp, tools=()):
    """The worker's whole environment. Only PATH is inherited, and that without the owner's folders."""
    home = owner_home()
    path = [*programs(tools)] + [
        p for p in os.environ.get("PATH", "").split(":")
        if p.startswith("/") and home not in (Path(p).resolve(), *Path(p).resolve().parents)]
    env = {
        "PATH": ":".join(path) or "/usr/bin:/bin",
        "HOME": str(temp / "home"),
        "USER": pwd.getpwuid(os.getuid()).pw_name,  # Claude Code finds its login by this name
        "LANG": "en_US.UTF-8",
        "SHELL": "/bin/bash",
        "TMPDIR": str(temp / "tmp"),
        "CLAUDE_CODE_TMPDIR": str(temp / "tmp"),
        "XDG_CACHE_HOME": str(temp / "tmp/cache"),
        "npm_config_cache": str(temp / "tmp/npm"),  # npm fails if it can't write in it
        "DISABLE_AUTOUPDATER": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_COUNT": str(len(GIT_CONFIG)),
    }
    for role in ("AUTHOR", "COMMITTER"):
        env.update({f"GIT_{role}_NAME": "hopper worker", f"GIT_{role}_EMAIL": "worker@hopper.invalid"})
    for number, (key, value) in enumerate(GIT_CONFIG.items()):
        env.update({f"GIT_CONFIG_KEY_{number}": key, f"GIT_CONFIG_VALUE_{number}": value})
    return env


def check_clone(clone):
    """Raise WallsError unless the clone is a plain one: no remote, no login, and no program that git would run."""
    git = Path(clone) / ".git"
    if git.is_symlink() or not git.is_dir():
        raise WallsError(f"{git} is not a folder")
    done = subprocess.run(["git", "config", "--file", str(git / "config"), "--no-includes", "--name-only", "--list"],
                          capture_output=True, text=True)
    if done.returncode:
        raise WallsError(f"can't read {git / 'config'}")
    if extra := sorted(set(done.stdout.split()) - PLAIN_CONFIG):
        raise WallsError(f"the clone's git config sets {', '.join(extra)}")
    hooks = [p.name for p in (git / "hooks").glob("*") if p.suffix != ".sample"]
    if hooks:
        raise WallsError(f"the clone has git hooks: {', '.join(sorted(hooks))}")
    for name in ("config.worktree", "commondir", "objects/info/alternates"):
        if (git / name).exists():
            raise WallsError(f"the clone has .git/{name}")
    # `git clone` of a local folder shares its files by hard links, and the worker may write in .git/objects.
    if any(p.stat().st_nlink > 1 for p in (git / "objects").rglob("*") if p.is_file()):
        raise WallsError("the clone shares files with another repository: clone with --no-hardlinks")


def prepare(clone, temp, plugin, tools):
    """A look at the clone, and a home for the worker. Returns the four as full paths, which are apart."""
    clone, temp = Path(clone).resolve(), Path(temp).resolve()
    plugin = Path(plugin).resolve() if plugin else None
    if clone in (temp, *temp.parents) or temp in clone.parents:
        raise WallsError("the clone and the temporary folder must be apart")
    if plugin and {clone, temp} & {plugin, *plugin.parents}:
        raise WallsError("the plugin's hooks run outside the sandbox, so it can't be where the worker writes")
    tools = [tool_folder(text) for text in tools]
    for tool in tools:
        if {clone, temp} & {tool, *tool.parents} or tool in (*clone.parents, *temp.parents):
            raise WallsError(f"tools: {tool} must be apart from the clone and the temporary folder")
    if set("*?[]") & set(str(clone)):
        raise WallsError(f"Claude Code would read this path as a pattern: {clone}")
    check_clone(clone)
    (temp / "tmp").mkdir(parents=True, exist_ok=True)
    # A home of its own, so that no setting, memory, skill or shell profile of the owner is there. Only the host
    # itself, outside the sandbox, can use the link to the Keychain, and it needs that to log in.
    (temp / "home/Library").mkdir(parents=True, exist_ok=True)
    keychains = temp / "home/Library/Keychains"
    if not keychains.is_symlink():
        keychains.symlink_to(owner_home() / "Library/Keychains")
    return clone, temp, plugin, tools


def command(clone, temp, model, cap_usd, hosts=(), plugin=None, tools=(), local_servers=False):
    """Return (argv, env) for a worker. Run it in `clone`, with the prompt on stdin.

    --restricted keeps the project's hooks, settings and MCP servers out, and with them its CLAUDE.md. A prompt
    that names `@CLAUDE.md` and `@AGENTS.md` brings the text back. `tools` are folders in the owner's home whose
    programs the worker's commands may run, and can't change. With `local_servers` they may listen on any address, and reach this computer's.
    """
    claude = shutil.which("claude")
    if not claude:
        raise WallsError("claude is not installed")
    clone, temp, plugin, tools = prepare(clone, temp, plugin, tools)
    if len(str(temp / "tmp")) > LONGEST_TMP:
        raise WallsError(f"the path of the temporary folder is too long: {temp}")
    argv = [claude, "-p", "--restricted", "--setting-sources", "", "--strict-mcp-config", "--no-chrome",
            "--no-session-persistence", "--permission-mode", "dontAsk", "--tools", ",".join(TOOLS),
            "--settings", json.dumps(settings(clone, temp, hosts, plugin, tools, local_servers)),
            "--model", model, "--max-budget-usd", f"{cap_usd:.2f}",
            "--output-format", "stream-json", "--verbose"]
    if plugin:
        argv += ["--plugin-dir", str(plugin)]
    return argv, environment(temp, tools)
