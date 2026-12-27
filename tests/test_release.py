"""Slice 002-03: release with release-please and per-host zips."""

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "scripts" / "build_release_zip.py"
HOSTS = ("claude", "codex", "copilot")
GITHUB = ROOT / ".github"


def run(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return subprocess.run([sys.executable, str(ZIP), *map(str, args)], env=env, cwd=cwd,
                          capture_output=True, text=True, timeout=60)


def version():
    return json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


def committed_plugin_jsons():
    names = {".claude-plugin/plugin.json", ".codex-plugin/plugin.json"}
    names |= {p.relative_to(ROOT).as_posix() for p in (ROOT / "hosts").rglob("plugin.json")}
    return names


# AC 1: release-please config: simple, v-tag without component, servo's changelog
# sections, and extra-files bumping every committed plugin.json.
def test_release_please_config():
    config = json.loads((GITHUB / "release-please-config.json").read_text())
    assert config["release-type"] == "simple"
    assert config["include-v-in-tag"] is True
    assert config["include-component-in-tag"] is False
    package = config["packages"]["."]
    bumped = {f["path"] for f in package["extra-files"]
              if f.get("type") == "json" and f.get("jsonpath") == "$.version"}
    assert bumped == committed_plugin_jsons()
    sections = [(s["type"], s["section"], s.get("hidden", False))
                for s in package["changelog-sections"]]
    assert sections == [
        ("feat", "Features", False), ("fix", "Bug Fixes", False),
        ("perf", "Performance", False), ("docs", "Documentation", False),
        ("chore", "Miscellaneous", True), ("refactor", "Refactoring", True),
        ("test", "Tests", True), ("ci", "CI", True), ("build", "Build", True)]


# AC 2: the first release release-please proposes is v0.1.0. With no earlier release
# (a manifest version of 0.0.0 counts as none), release-please proposes
# `initial-version`, which defaults to 1.0.0; a Release-As footer or `release-as`
# would override it. After the first release the manifest moves on, and the
# plugin.json versions must move with it.
def test_first_release_is_0_1_0():
    config = json.loads((GITHUB / "release-please-config.json").read_text())
    package = config["packages"]["."]
    assert package.get("initial-version", config.get("initial-version")) == "0.1.0"
    assert "release-as" not in config and "release-as" not in package
    current = json.loads((GITHUB / ".release-please-manifest.json").read_text())["."]
    for rel in committed_plugin_jsons():
        assert json.loads((ROOT / rel).read_text())["version"] == current, rel
    if current == "0.0.0":  # before the first release, nothing may override it
        log = subprocess.run(["git", "log", "--format=%B"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout
        # release-please acts only on a `Release-As:` footer line (case-insensitive).
        assert not re.search(r"^release-as:\s*\S", log, re.M | re.I)


# AC 3: one zip per host holding exactly that host's committed package.
def zip_files(path):
    with zipfile.ZipFile(path) as z:
        return {i.filename: (z.read(i), bool((i.external_attr >> 16) & 0o111))
                for i in z.infolist() if not i.is_dir()}


def package_files(host):
    root = ROOT / "hosts" / host
    return {p.relative_to(root).as_posix(): (p.read_bytes(), os.access(p, os.X_OK))
            for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}  # a package may have been run here


@pytest.mark.parametrize("host", HOSTS)
def test_zip_holds_exactly_the_committed_package(tmp_path, host):
    r = run("--host", host, "--version", version(), "--out", tmp_path)
    assert r.returncode == 0, r
    out = tmp_path / f"hopper-{host}-v{version()}.zip"
    assert sorted(p.name for p in tmp_path.iterdir()) == [out.name]
    assert zip_files(out) == package_files(host)


def test_zip_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        assert run("--host", "codex", "--version", version(), "--out", d).returncode == 0
    name = f"hopper-codex-v{version()}.zip"
    assert (a / name).read_bytes() == (b / name).read_bytes()


def test_unknown_host_exits_2(tmp_path):
    r = run("--host", "vscode", "--version", version(), "--out", tmp_path)
    assert r.returncode == 2, r
    assert not list(tmp_path.iterdir())


def test_missing_package_manifest_exits_2(tmp_path):
    import shutil
    fake = tmp_path / "repo"
    shutil.copytree(ROOT / "scripts", fake / "scripts")
    shutil.copytree(ROOT / "hosts" / "claude", fake / "hosts" / "claude")
    (fake / "hosts" / "claude" / ".claude-plugin" / "plugin.json").unlink()
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(fake / "scripts" / "build_release_zip.py"),
                        "--host", "claude", "--version", "0.0.0", "--out", tmp_path / "d"],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2, r
    assert "Traceback" not in r.stderr and "plugin.json" in r.stderr
    assert not (tmp_path / "d").exists()


def test_version_mismatch_exits_2(tmp_path):
    r = run("--host", "claude", "--version", "9.9.9", "--out", tmp_path)
    assert r.returncode == 2, r
    assert "9.9.9" in r.stderr
    assert not list(tmp_path.iterdir())


# AC 4: --smoke-test extracts, checks the manifest, runs the CLI's --help.
@pytest.mark.parametrize("host", HOSTS)
def test_smoke_test_passes_a_good_zip(tmp_path, host):
    assert run("--host", host, "--version", version(), "--out", tmp_path).returncode == 0
    r = run("--host", host, "--smoke-test", tmp_path / f"hopper-{host}-v{version()}.zip")
    assert r.returncode == 0, r


def rezip(src, dst, drop=(), replace=None):
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            if info.filename in drop:
                continue
            data = zin.read(info)
            if replace and info.filename in replace:
                data = replace[info.filename]
            zout.writestr(info, data)


@pytest.mark.parametrize("host,manifest", [
    ("claude", ".claude-plugin/plugin.json"),
    ("codex", "plugins/hopper/.codex-plugin/plugin.json"),
    ("copilot", ".plugin/plugin.json")])
def test_smoke_test_fails_a_zip_missing_its_manifest(tmp_path, host, manifest):
    assert run("--host", host, "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"hopper-{host}-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, drop={manifest})
    r = run("--host", host, "--smoke-test", bad)
    assert r.returncode != 0, r
    assert "manifest" in r.stdout + r.stderr


def test_smoke_test_fails_a_zip_whose_manifest_is_not_hoppers(tmp_path):
    assert run("--host", "copilot", "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"hopper-copilot-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, replace={".plugin/plugin.json": b'{"name": "servo", "version": "1"}'})
    r = run("--host", "copilot", "--smoke-test", bad)
    assert r.returncode != 0, r
    assert "manifest" in r.stdout + r.stderr


@pytest.mark.parametrize("content", [None, b"not a zip"])
def test_smoke_test_fails_a_missing_or_corrupt_zip(tmp_path, content):
    path = tmp_path / "hopper-claude-v0.0.0.zip"
    if content is not None:
        path.write_bytes(content)
    r = run("--host", "claude", "--smoke-test", path)
    assert r.returncode == 1, r
    assert r.stdout.startswith("FAIL:") and "Traceback" not in r.stderr


def test_smoke_test_fails_a_zip_whose_cli_is_broken(tmp_path):
    assert run("--host", "claude", "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"hopper-claude-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, replace={"hopper/cli.py": b"raise SystemExit(3)\n"})
    r = run("--host", "claude", "--smoke-test", bad)
    assert r.returncode != 0, r


# AC 5: release.yml runs release-please on pushes to main; on a release it builds,
# smoke-tests and uploads the three zips, and no alias zip.
def test_release_workflow():
    wf = (GITHUB / "workflows" / "release.yml").read_text()
    assert re.search(r'^"on":\n  push:\n    branches: \[main\]$', wf, re.M)
    assert "uses: googleapis/release-please-action@" in wf
    assert "config-file: .github/release-please-config.json" in wf
    assert "manifest-file: .github/.release-please-manifest.json" in wf
    assert "if: needs.release-please.outputs.release_created == 'true'" in wf
    assert "if: false" not in wf
    zips = set(re.findall(r"dist/([^\"\n]*?)\.zip", wf))
    assert zips == {f"hopper-{h}-v${{{{ env.VERSION }}}}" for h in HOSTS}, zips
    for host in HOSTS:
        assert re.search(rf"build_release_zip\.py\s+\\?\s*--host {host}\s+\\?\s*--version", wf)
        assert re.search(rf"--host {host}\s+\\?\s*--smoke-test", wf)
    upload = wf[wf.index("gh release upload"):]
    for host in HOSTS:
        assert f"dist/hopper-{host}-v" in upload


# AC 6: nothing tags or releases by hand.
def test_nothing_tags_or_releases_by_hand():
    for path in (GITHUB / "workflows").glob("*.yml"):
        text = path.read_text()
        assert "git tag" not in text and "gh release create" not in text, path
    for path in (ROOT / "scripts").glob("*.py"):
        text = path.read_text()
        assert "git tag" not in text and "gh release" not in text, path
