import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
}


def env(path_prefix=None):
    e = dict(os.environ, **GIT_ENV)
    e["PYTHONPATH"] = str(ROOT) + os.pathsep + e.get("PYTHONPATH", "")
    if path_prefix:
        e["PATH"] = str(path_prefix) + os.pathsep + e["PATH"]
    return e


def git(*args, cwd):
    out = subprocess.run(["git", *args], cwd=cwd, env=env(), check=True,
                         capture_output=True, text=True)
    return out.stdout.strip()


def hopper(*args, cwd, path_prefix=None, env_extra=None, keep_hopper_jig=True):
    e = env(path_prefix)
    if not keep_hopper_jig:
        e.pop("HOPPER_JIG", None)
    e.update(env_extra or {})
    return subprocess.run([sys.executable, "-m", "hopper", *args], cwd=cwd,
                          env=e, capture_output=True, text=True, timeout=60)


def start_hopper(*args, cwd):
    return subprocess.Popen([sys.executable, "-m", "hopper", *args], cwd=cwd, env=env(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def remote_ref(bare, ref):
    """The SHA of ref on the bare remote, or None if it does not exist."""
    out = git("for-each-ref", "--format=%(objectname)", ref, cwd=bare)
    return out or None


def remote_refs(bare):
    return git("for-each-ref", "--format=%(refname) %(objectname)", cwd=bare)


def commit(clone, name):
    (Path(clone) / name).write_text(name)
    git("add", name, cwd=clone)
    git("commit", "-qm", name, cwd=clone)
    return git("rev-parse", "HEAD", cwd=clone)


@pytest.fixture
def repo(tmp_path):
    """A bare remote whose default branch is main, and a clone of it (`work`)."""
    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", "-b", "main", str(bare), cwd=tmp_path)
    seed = tmp_path / "seed"
    git("clone", "-q", str(bare), str(seed), cwd=tmp_path)
    git("checkout", "-q", "-b", "main", cwd=seed)
    commit(seed, "a")
    git("push", "-q", "origin", "main", cwd=seed)
    work = tmp_path / "work"
    git("clone", "-q", str(bare), str(work), cwd=tmp_path)

    class Repo:
        pass

    r = Repo()
    r.tmp, r.bare, r.seed, r.work = tmp_path, bare, seed, work
    r.tip = lambda: remote_ref(bare, "refs/heads/main")
    return r
