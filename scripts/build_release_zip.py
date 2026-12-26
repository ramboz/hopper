#!/usr/bin/env python3
"""Build and smoke-test hopper's per-host release zips from the committed hosts/ packages.

    build_release_zip.py --host claude --version 0.1.0     # writes dist/hopper-claude-v0.1.0.zip
    build_release_zip.py --host claude --smoke-test <zip>  # extract, check manifest, run --help

Exit 2 for an unknown host or a version that doesn't match the package's plugin.json;
the smoke test exits 1 on any failed step.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# host -> (manifest, CLI entry), relative to the package root (= the zip root)
HOSTS = {
    "claude": (".claude-plugin/plugin.json", "bin/hopper"),
    "codex": ("plugins/hopper/.codex-plugin/plugin.json", "plugins/hopper/bin/hopper"),
    "copilot": (".plugin/plugin.json", "bin/hopper"),
}
MTIME = (2026, 1, 1, 0, 0, 0)


def build(host, version, out):
    package = ROOT / "hosts" / host
    try:
        manifest = json.loads((package / HOSTS[host][0]).read_text())
    except (OSError, ValueError) as e:
        print(f"hopper: cannot read {host}'s plugin.json: {e}", file=sys.stderr)
        return 2
    if manifest.get("version") != version:
        print(f"hopper: --version {version} does not match {host}'s plugin.json "
              f"version {manifest.get('version')!r}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"hopper-{host}-v{version}.zip"
    with zipfile.ZipFile(target, "w") as z:
        for path in sorted(package.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            info = zipfile.ZipInfo(path.relative_to(package).as_posix(), MTIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o755 if os.access(path, os.X_OK) else 0o644) << 16
            z.writestr(info, path.read_bytes())
    print(target)
    return 0


def smoke_test(host, zip_path):
    manifest_rel, entry_rel = HOSTS[host]
    with tempfile.TemporaryDirectory(prefix="hopper-smoke-") as tmp:
        tmp = Path(tmp)
        try:
            with zipfile.ZipFile(zip_path) as z:
                for info in z.infolist():
                    if info.filename.startswith("/") or ".." in Path(info.filename).parts:
                        return fail(f"unsafe path in zip: {info.filename}")
                z.extractall(tmp)
        except (OSError, zipfile.BadZipFile) as e:
            return fail(f"cannot read {zip_path}: {e}")
        try:
            manifest = json.loads((tmp / manifest_rel).read_text())
        except (OSError, ValueError) as e:
            return fail(f"manifest {manifest_rel}: {e}")
        if manifest.get("name") != "hopper" or not manifest.get("version"):
            return fail(f"manifest {manifest_rel}: needs name 'hopper' and a version")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        r = subprocess.run([sys.executable, str(tmp / entry_rel), "run", "--help"],
                           cwd=tmp, env=env, capture_output=True, text=True, timeout=60)
        if r.returncode != 0 or "usage: hopper run" not in r.stdout:
            return fail(f"{entry_rel} run --help exited {r.returncode}: {r.stderr.strip()}")
    print(f"OK: {zip_path} ({host} {manifest['version']})")
    return 0


def fail(message):
    print(f"FAIL: {message}")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", required=True, choices=sorted(HOSTS))
    parser.add_argument("--version")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--smoke-test", type=Path, metavar="ZIP")
    args = parser.parse_args(argv)
    if args.smoke_test:
        return smoke_test(args.host, args.smoke_test)
    if not args.version:
        parser.error("--version is required to build")
    return build(args.host, args.version, args.out)


if __name__ == "__main__":
    sys.exit(main())
