#!/usr/bin/env python3
"""Build hopper's committed host packages (Claude Code, Codex, Copilot CLI) from one source.

Source: the `hopper/` package, `skills/hopper/` (one SKILL.md plus a wake recipe per
host), `skills/setup/` (Claude Code only), LICENSE, and the root Claude and Codex plugin manifests. `--check` rebuilds into
a scratch directory and names every file that differs from the committed `hosts/`.
"""

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGEN = "python3 scripts/build_host_packages.py"

def installed_cli(root, depth):
    """Run the CLI from wherever a host's install put it. Only Claude Code fills in a
    plugin's path in skill text, and Copilot CLI names a direct install's folder itself.
    `find`, not a glob: zsh stops at a pattern that matches nothing. With no install it
    names a missing file, for exit 2: `python3 ""` would run the target repo's own
    __main__.py, or exit 1, which `claim` uses for a slice someone holds."""
    return (f'python3 "$(find -L "{root}" -maxdepth {depth} -path "*/bin/hopper"'
            ' | sort -V | tail -n 1 | grep . || echo /hopper-not-installed)"')


# host -> (package dir under hosts/, manifest path, skill dir, how the skill runs the CLI)
HOSTS = {
    "claude": ("claude", ".claude-plugin/plugin.json", "skills/hopper",
               'python3 "${CLAUDE_PLUGIN_ROOT}/bin/hopper"'),
    "codex": ("codex/plugins/hopper", ".codex-plugin/plugin.json", "skills/hopper",
              installed_cli("${CODEX_HOME:-$HOME/.codex}/plugins/cache", 5)),
    "copilot": ("copilot", ".plugin/plugin.json", ".github/skills/hopper",
                installed_cli("${COPILOT_HOME:-$HOME/.copilot}/installed-plugins", 4)),
}

# Said right under the skill's commands, where a host needs it.
CLI_NOTE = {"copilot": """
These commands run the installed hopper. If this skill came from a `--plugin-dir` folder, or
more than one hopper is installed, run `python3 <plugin folder>/bin/hopper` instead, with the
folder this skill was loaded from.
"""}

CLI_ENTRY = '''#!/usr/bin/env python3
"""hopper CLI entry for this plugin package."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from hopper.cli import main  # noqa: E402

sys.exit(main())
'''

CODEX_MARKETPLACE = {
    "name": "hopper",
    "interface": {"displayName": "hopper"},
    "plugins": [{
        "name": "hopper",
        "source": {"source": "local", "path": "./plugins/hopper"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Engineering",
    }],
}


def write(path, data, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)
    path.chmod(0o755 if executable else 0o644)


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def build_package(src, pkg, host):
    _, manifest, skill_dir, cli = HOSTS[host]
    for py in sorted((src / "hopper").glob("*.py")):
        write(pkg / "hopper" / py.name, py.read_bytes())
    write(pkg / "bin" / "hopper", CLI_ENTRY, executable=True)
    write(pkg / "LICENSE", (src / "LICENSE").read_bytes())
    skill = (src / "skills/hopper/SKILL.md").read_text()
    wake = (src / f"skills/hopper/wake/{host}.md").read_text().strip()
    write(pkg / skill_dir / "SKILL.md", skill.replace("{{WAKE}}", wake).replace("{{HOPPER}}", cli)
          .replace("{{CLI_NOTE}}\n", CLI_NOTE.get(host, "")))
    if host == "claude":  # setting a project up needs Claude Code on this computer anyway, as the worker does
        for path in sorted(p for p in (src / "skills/setup").iterdir() if p.is_file()):
            write(pkg / "skills/setup" / path.name, path.read_bytes(), executable=path.stat().st_mode & 0o111 != 0)
    if host == "copilot":
        claude = json.loads((src / ".claude-plugin/plugin.json").read_text())
        data = dump({"name": claude["name"], "version": claude["version"],
                     "description": claude["description"], "skills": ".github/skills"})
    else:
        data = (src / manifest).read_bytes()
    write(pkg / manifest, data)


def build(src, out):
    """Write all three packages under out, replacing what is there."""
    for host, (rel, *_) in HOSTS.items():
        top = out / rel.split("/")[0]
        if top.exists():
            shutil.rmtree(top)
        build_package(src, out / rel, host)
    write(out / "codex/.agents/plugins/marketplace.json", dump(CODEX_MARKETPLACE))


def tree(root):
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mode & 0o111 != 0)
            for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts} if root.is_dir() else {}


def check(src, hosts):
    with tempfile.TemporaryDirectory(prefix="hopper-hosts-") as scratch:
        build(src, Path(scratch))
        expected = tree(Path(scratch))
    committed = tree(hosts)
    drift = sorted(k for k in expected.keys() | committed.keys()
                   if expected.get(k) != committed.get(k))
    if not drift:
        print("OK: committed host packages match the source.")
        return 0
    print("ERROR: committed host packages differ from the source:")
    for rel in drift:
        print(f"  - hosts/{rel}")
    print(f"Regenerate and commit them with: {REGEN}")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--hosts-root", type=Path)
    parser.add_argument("--check", action="store_true", help="fail if hosts/ is stale")
    args = parser.parse_args(argv)
    hosts = args.hosts_root or args.source_root / "hosts"
    try:
        if args.check:
            return check(args.source_root, hosts)
        build(args.source_root, hosts)
    except (OSError, ValueError, KeyError) as e:
        print(f"ERROR: could not build host packages: {e}", file=sys.stderr)
        return 1
    print(f"OK: built {', '.join(HOSTS)} packages under {hosts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
