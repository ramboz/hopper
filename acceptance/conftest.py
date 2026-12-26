"""The acceptance tests use the stand-ins for GitHub, Claude Code and servo in tests/conftest.py."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
about = importlib.util.spec_from_file_location("stand_ins", ROOT / "tests/conftest.py")
sys.modules["stand_ins"] = stand_ins = importlib.util.module_from_spec(about)
about.loader.exec_module(stand_ins)
world, ready = stand_ins.world, stand_ins.ready
