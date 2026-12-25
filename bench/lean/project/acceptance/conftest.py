"""Run the real command line against a log in a temporary folder."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


class Tally:
    def __init__(self, folder: Path):
        self.log = folder / "log.jsonl"
        self.folder = folder

    def __call__(self, *args):
        env = {**os.environ, "TALLY_FILE": str(self.log), "PYTHONPATH": str(ROOT),
               "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run([sys.executable, "-m", "tally", *map(str, args)], cwd=self.folder,
                              env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)

    def ok(self, *args):
        done = self(*args)
        assert done.returncode == 0, done.stderr
        return done.stdout.splitlines()


@pytest.fixture
def tally(tmp_path):
    return Tally(tmp_path)
