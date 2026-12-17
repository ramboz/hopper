#!/usr/bin/env python3
"""Validate hopper's plugin manifests and marketplace files.

Every error names the file and the field. Exit 0 when all agree, 1 otherwise.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "hopper"
REQUIRED = ("name", "version", "description")

# plugin.json path -> extra required fields. The first one sets the expected version.
MANIFESTS = {
    ".claude-plugin/plugin.json": (),
    ".codex-plugin/plugin.json": ("skills", "interface"),
    "hosts/claude/.claude-plugin/plugin.json": (),
    "hosts/codex/plugins/hopper/.codex-plugin/plugin.json": ("skills", "interface"),
    "hosts/copilot/.plugin/plugin.json": ("skills",),
}

# marketplace path -> the hopper entry's expected `source`
MARKETPLACES = {
    ".claude-plugin/marketplace.json": {"source": "git-subdir", "path": "hosts/claude"},
    ".agents/plugins/marketplace.json": {"source": "local",
                                         "path": "./hosts/codex/plugins/hopper"},
    "hosts/codex/.agents/plugins/marketplace.json": {"source": "local",
                                                     "path": "./plugins/hopper"},
    ".github/plugin/marketplace.json": "./hosts/copilot",
}


def load(root, rel, errors):
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"{rel}: missing")
    except (OSError, ValueError) as e:
        errors.append(f"{rel}: not valid JSON ({e})")
    else:
        if isinstance(data, dict):
            return data
        errors.append(f"{rel}: must be a JSON object")
    return None


def source_errors(rel, source, expected):
    if isinstance(expected, str):
        return [] if source == expected else [f"{rel}: plugins[hopper].source must be {expected!r}"]
    if not isinstance(source, dict):
        return [f"{rel}: plugins[hopper].source must be an object"]
    return [f"{rel}: plugins[hopper].source.{k} must be {v!r}"
            for k, v in expected.items() if source.get(k) != v]


def validate(root):
    errors = []
    version = None
    for rel, extra in MANIFESTS.items():
        data = load(root, rel, errors)
        if data is None:
            continue
        for field in REQUIRED + extra:
            if not data.get(field):
                errors.append(f"{rel}: missing field {field!r}")
        if data.get("name") and data["name"] != NAME:
            errors.append(f"{rel}: field 'name' must be {NAME!r}")
        if version is None:
            version = data.get("version")
        elif data.get("version") and data["version"] != version:
            errors.append(f"{rel}: field 'version' is {data['version']!r}, "
                          f"but .claude-plugin/plugin.json has {version!r}")
    for rel, expected in MARKETPLACES.items():
        data = load(root, rel, errors)
        if data is None:
            continue
        if data.get("name") != NAME:
            errors.append(f"{rel}: field 'name' must be {NAME!r}")
        plugins = data.get("plugins")
        entry = next((p for p in plugins if isinstance(p, dict) and p.get("name") == NAME),
                     None) if isinstance(plugins, list) else None
        if entry is None:
            errors.append(f"{rel}: field 'plugins' has no {NAME!r} entry")
        else:
            errors += source_errors(rel, entry.get("source"), expected)
    return errors, version


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    errors, version = validate(parser.parse_args(argv).root)
    for error in errors:
        print(f"FAIL: {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"OK: {len(MANIFESTS)} plugin manifests and {len(MARKETPLACES)} marketplaces "
          f"agree ({NAME} {version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
