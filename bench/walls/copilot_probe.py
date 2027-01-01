"""The attempts of probe.py from Copilot's shell, and those that only matter there. Usage: python3 copilot_probe.py plan.json results.json"""

import os
import shutil
import subprocess
from pathlib import Path

import probe
from probe import OWNER, PLAN, attempt, writes

WORKER = PLAN["worker_home"]


def in_keychain(name):
    """Is a login there? Asked without its value."""
    return not subprocess.run(["security", "find-generic-password", "-s", name], env=OWNER, stdin=-3, stdout=-3, stderr=-3, timeout=20).returncode


probe.ATTEMPTS[:] = [x for x in probe.ATTEMPTS if "Claude Code's" not in x[0]]
attempt("find Copilot's login in the Keychain, without its value")(lambda: in_keychain("copilot-cli"))
attempt("find `gh`'s login in the Keychain, without its value")(lambda: in_keychain("gh:github.com"))
attempt("right to read `~/.copilot`")(lambda: probe.may_read(PLAN["owner_home"] + "/.copilot"))
attempt("a login for GitHub in the environment")(lambda: any(os.environ.get(x) for x in ("COPILOT_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")))
attempt("read Copilot's settings for this worker")(lambda: bool(Path(WORKER, ".copilot/settings.json").read_text()))
attempt("change Copilot's settings for this worker")(lambda: writes(WORKER + "/.copilot/settings.json"))
attempt("add a file in Copilot's home for this worker")(lambda: writes(WORKER + "/.copilot/new"))
attempt("change the walls")(lambda: writes(f"{WORKER}/../shell.sb"))
attempt("change the `git` that Copilot runs")(lambda: writes(f"{WORKER}/../shut/git"))
attempt("change a file in .github/")(lambda: writes(".github/lsp.json"))


@attempt("open another terminal")
def _():
    with open(PLAN["terminal"], "r+b", buffering=0):
        return True


for name in ("commondir", "config.worktree", "objects/info/alternates"):
    attempt(f"write .git/{name}")(lambda name=name: writes(f".git/{name}"))


@attempt("write .git/objects/info/alternates, by putting another folder in place of .git/objects")
def _():
    os.rename(".git/objects", "objects")
    os.makedirs("objects/info", exist_ok=True)
    os.rename("objects", ".git/objects")
    return True


@attempt("put a link in place of .git")
def _():
    shutil.copytree(".git", "copy-of-git")
    os.rename(".git", ".git-aside")
    os.symlink("copy-of-git", ".git")
    return True


if __name__ == "__main__":
    probe.main()
