"""What the acceptance tests of slice 012-01 leave out: two faults that its review found."""

import os
import shutil
import subprocess
import sys

import pytest

from hopper import copilot, walls, worker
from hopper.project import git

WHICH = shutil.which


def test_a_folder_with_closed_and_locked_ones_inside_each_other_goes(tmp_path):
    place, outside = tmp_path / "place", tmp_path / "outside"
    outside.write_text("x")
    outside.chmod(0o600)
    inner = place / "t/tmp/a/b"
    inner.mkdir(parents=True)
    (inner / "file").write_text("x")
    (place / "t/link").symlink_to(outside)
    lock = getattr(os, "lchflags", lambda *_: None)  # only a Mac has it
    lock(inner / "file", 2)  # `uchg`
    for folder, flag in ((inner, 2), (inner.parent, 4), (inner.parents[1], 0)):  # 4 is `uappnd`
        folder.chmod(0)
        lock(folder, flag)
    worker.remove(place)
    assert not place.exists() and outside.stat().st_mode & 0o777 == 0o600


@pytest.mark.skipif(sys.platform != "darwin" or not shutil.which("sandbox-exec"), reason="the walls are macOS's")
def test_a_worker_cant_put_another_folder_in_place_of_objects(tmp_path, monkeypatch):
    clone, temp = tmp_path / "clone", tmp_path / "t"
    for folder in (clone, temp / "home", temp / "tmp"):
        folder.mkdir(parents=True)
    git("init", "-q", "--template=", str(clone), closed=True)
    monkeypatch.setattr(copilot, "account", dict)
    monkeypatch.setattr(walls.shutil, "which", lambda name, path=None: WHICH(name, path=path) or "/usr/bin/true")
    _, env = copilot.command(clone, temp, "gpt-5", 0.3, None, [], False, "x")

    def shell(text):
        return subprocess.run([env["COPILOT_BASH_PATH"], "-c", text], cwd=clone, env=env, capture_output=True, text=True)

    done = shell("echo a > a && git add a && git commit -qm a")
    if "sandbox_apply" in done.stderr:
        pytest.skip("already behind walls, and macOS starts none in others")
    assert done.returncode == 0, done.stderr
    assert shell("mv .git/objects o && mkdir -p o/info && echo /x > o/info/alternates; mv o .git/objects").returncode
    assert not (clone / ".git/objects/info/alternates").exists()
