"""Slice 002-01: host packages from one source."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "scripts" / "build_host_packages.py"
VALIDATE = ROOT / "scripts" / "validate_manifests.py"
HOSTS = ("claude", "codex", "copilot")
PKG = {"claude": "claude", "codex": "codex/plugins/hopper", "copilot": "copilot"}
MANIFEST = {"claude": ".claude-plugin/plugin.json", "codex": ".codex-plugin/plugin.json",
            "copilot": ".plugin/plugin.json"}
SKILL = {"claude": "skills/hopper/SKILL.md", "codex": "skills/hopper/SKILL.md",
         "copilot": ".github/skills/hopper/SKILL.md"}
SOURCES = ("hopper", "skills", "LICENSE", ".claude-plugin", ".codex-plugin", ".agents",
           ".github/plugin", "hosts")


def run(script, *args):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return subprocess.run([sys.executable, str(script), *map(str, args)], env=env,
                          capture_output=True, text=True, timeout=60)


def files(root):
    """{relative path: (bytes, executable)} for every file under root."""
    return {p.relative_to(root).as_posix(): (p.read_bytes(), os.access(p, os.X_OK))
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def src(tmp_path):
    """A copy of the repository's package sources and committed packages."""
    out = tmp_path / "src"
    for name in SOURCES:
        s, d = ROOT / name, out / name
        if s.is_dir():
            shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif s.is_file():
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)
    return out


def build(src, hosts_root=None):
    r = run(BUILD, "--source-root", src, "--hosts-root", hosts_root or src / "hosts")
    assert r.returncode == 0, r
    return hosts_root or src / "hosts"


# AC 1: three packages, each with the hopper package, a CLI entry, the skill and LICENSE,
# and nothing from jig or servo.
@pytest.mark.parametrize("host", HOSTS)
def test_each_package_holds_cli_skill_and_license(src, tmp_path, host):
    hosts = build(src, tmp_path / "out")
    pkg = hosts / PKG[host]
    assert json.loads((pkg / MANIFEST[host]).read_text())["name"] == "hopper"
    assert (pkg / "hopper" / "cli.py").is_file() and (pkg / "hopper" / "claim.py").is_file()
    assert os.access(pkg / "bin" / "hopper", os.X_OK)
    assert (pkg / SKILL[host]).is_file()
    assert (pkg / "LICENSE").is_file()
    names = files(pkg)
    assert not [n for n in names if "jig" in n.split("/") or "servo" in n.split("/")
                or "test" in n or "__pycache__" in n or n.endswith(".pyc")], names


# AC 2: root marketplace and manifest files point at the packages.
def test_root_marketplaces_point_at_the_packages():
    def load(rel):
        return json.loads((ROOT / rel).read_text())

    assert load(".claude-plugin/plugin.json")["name"] == "hopper"
    assert load(".codex-plugin/plugin.json")["name"] == "hopper"
    claude = load(".claude-plugin/marketplace.json")["plugins"][0]
    assert claude["source"]["source"] == "git-subdir"
    assert claude["source"]["path"] == "hosts/claude"
    codex = load(".agents/plugins/marketplace.json")["plugins"][0]
    assert codex["source"] == {"source": "local", "path": "./hosts/codex/plugins/hopper"}
    copilot = load(".github/plugin/marketplace.json")["plugins"][0]
    assert copilot["source"] == "./hosts/copilot"
    for entry in (claude, codex, copilot):
        assert entry["name"] == "hopper"
    for rel in ("hosts/claude", "hosts/codex/plugins/hopper", "hosts/copilot"):
        assert (ROOT / rel).is_dir(), rel


# AC 3: building twice gives byte-identical output (modes included).
def test_build_is_deterministic(src, tmp_path):
    a = build(src, tmp_path / "a")
    b = build(src, tmp_path / "b")
    assert files(a) and files(a) == files(b)


# AC 4: --check exits 0 when in sync, 1 naming the file when one side changed alone.
def test_check_passes_on_the_committed_packages():
    r = run(BUILD, "--check")
    assert r.returncode == 0, r


def test_check_names_a_changed_source_file(src):
    (src / "skills" / "hopper" / "wake" / "codex.md").write_text("changed\n")
    r = run(BUILD, "--source-root", src, "--hosts-root", src / "hosts", "--check")
    assert r.returncode == 1, r
    assert "hosts/codex/plugins/hopper/skills/hopper/SKILL.md" in r.stdout


def test_check_names_a_changed_package_file(src):
    target = src / "hosts" / "copilot" / "hopper" / "claim.py"
    target.write_text(target.read_text() + "# edited by hand\n")
    r = run(BUILD, "--source-root", src, "--hosts-root", src / "hosts", "--check")
    assert r.returncode == 1, r
    assert "hosts/copilot/hopper/claim.py" in r.stdout


def test_check_names_an_extra_package_file(src):
    (src / "hosts" / "claude" / "stray.txt").write_text("x")
    r = run(BUILD, "--source-root", src, "--hosts-root", src / "hosts", "--check")
    assert r.returncode == 1, r
    assert "hosts/claude/stray.txt" in r.stdout


# AC 5: validate_manifests exits 0 on the committed manifests; 1 naming file and field.
def test_validate_passes_on_the_committed_manifests():
    r = run(VALIDATE)
    assert r.returncode == 0, r


def edit_json(path, change):
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, indent=2) + "\n")


def test_validate_names_a_missing_field(src):
    edit_json(src / ".codex-plugin" / "plugin.json", lambda d: d.pop("description"))
    r = run(VALIDATE, "--root", src)
    assert r.returncode == 1, r
    assert ".codex-plugin/plugin.json" in r.stderr and "description" in r.stderr


def test_validate_names_invalid_json(src):
    (src / ".github" / "plugin" / "marketplace.json").write_text("{not json")
    r = run(VALIDATE, "--root", src)
    assert r.returncode == 1, r
    assert ".github/plugin/marketplace.json" in r.stderr


def test_validate_names_disagreeing_versions(src):
    edit_json(src / "hosts" / "copilot" / ".plugin" / "plugin.json",
              lambda d: d.update(version="9.9.9"))
    r = run(VALIDATE, "--root", src)
    assert r.returncode == 1, r
    assert "hosts/copilot/.plugin/plugin.json" in r.stderr and "version" in r.stderr


def test_validate_names_a_wrong_marketplace_source(src):
    edit_json(src / ".agents" / "plugins" / "marketplace.json",
              lambda d: d["plugins"][0]["source"].update(path="./elsewhere"))
    r = run(VALIDATE, "--root", src)
    assert r.returncode == 1, r
    assert ".agents/plugins/marketplace.json" in r.stderr and "source" in r.stderr


# AC 6: each package's CLI entry runs `hopper claim --help` from a copy outside the repo.
@pytest.mark.parametrize("host", HOSTS)
def test_cli_entry_runs_from_a_copy_outside_the_repo(src, tmp_path, host):
    hosts = build(src, tmp_path / "out")
    copy = tmp_path / "installed" / host
    shutil.copytree(hosts / PKG[host], copy)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(copy / "bin" / "hopper"), "claim", "--help"],
                       cwd=elsewhere, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r
    assert "NNN-MM" in r.stdout


# AC 7: each skill names its host's wake recipe; Codex's states the v0 worker limit.
RECIPES = {"claude": ("Routine", "/loop"), "copilot": ("/every",),
           "codex": ("automation",)}


@pytest.mark.parametrize("host", HOSTS)
def test_skill_names_the_hosts_wake_recipe(src, tmp_path, host):
    hosts = build(src, tmp_path / "out")
    text = (hosts / PKG[host] / SKILL[host]).read_text()
    assert text.startswith("---\nname: hopper\n")
    assert "{{" not in text
    for word in RECIPES[host]:
        assert word in text
    others = [w for h, ws in RECIPES.items() if h != host for w in ws
              if w not in RECIPES[host]]
    assert not [w for w in others if w in text], others
    assert ("cannot launch a Codex worker" in text) == (host == "codex")
    assert ("--allow-codex" in text) == (host == "codex")
    assert "bin/hopper" in text


# AC 8: MIT LICENSE at the root and in each package.
@pytest.mark.parametrize("host", HOSTS)
def test_license_at_root_and_in_each_package(host):
    root = (ROOT / "LICENSE").read_text()
    assert root.startswith("MIT License\n\nCopyright (c) 2026 Julien Ramboz\n")
    assert (ROOT / "hosts" / PKG[host] / "LICENSE").read_text() == root


def test_check_ignores_bytecode_from_running_a_package_in_place(src):
    cache = src / "hosts" / "claude" / "hopper" / "__pycache__"
    cache.mkdir()
    (cache / "cli.cpython-39.pyc").write_bytes(b"\0")
    r = run(BUILD, "--source-root", src, "--hosts-root", src / "hosts", "--check")
    assert r.returncode == 0, r


def test_check_names_a_package_file_whose_mode_changed(src):
    (src / "hosts" / "claude" / "bin" / "hopper").chmod(0o644)
    r = run(BUILD, "--source-root", src, "--hosts-root", src / "hosts", "--check")
    assert r.returncode == 1, r
    assert "hosts/claude/bin/hopper" in r.stdout


# 003-03 AC 1-2: each recipe gives the folder, environment, exact capped command,
# one pass per wake, and why overlapping wakes are safe.
CAPPED = {"claude": "run --once --host claude --budget-usd",
          "copilot": "run --once --host copilot --credits",
          "codex": "run --once --host claude --budget-usd"}


@pytest.mark.parametrize("host", HOSTS)
def test_wake_recipe_is_complete(src, tmp_path, host):
    hosts = build(src, tmp_path / "out")
    text = (hosts / PKG[host] / SKILL[host]).read_text()
    wake = " ".join(text.split("## Waking hopper on a schedule", 1)[1].split())
    for word in ("clone of the target repository", "HOPPER_JIG", "HOPPER_SERVO",
                 "One wake is one pass", "Overlapping wakes are safe", "finds it claimed"):
        assert word in wake, word
    assert f"hopper {CAPPED[host]}" in wake, wake


# B-wake-recipe-plugin-root: a prompt pasted into a scheduler reaches the shell as typed,
# where ${CLAUDE_PLUGIN_ROOT} / ${PLUGIN_ROOT} are empty, so `python3 "/bin/hopper"`
# failed on Claude Code. The prompt must name the hopper skill, which knows the path.
@pytest.mark.parametrize("host", HOSTS)
def test_wake_prompt_goes_through_the_skill(src, tmp_path, host):
    hosts = build(src, tmp_path / "out")
    text = (hosts / PKG[host] / SKILL[host]).read_text()
    wake = text.split("## Waking hopper on a schedule", 1)[1]
    blocks = [b for b in wake.split("```")[1::2] if "[shell_environment_policy]" not in b]
    assert blocks, wake
    for prompt in blocks:
        assert "hopper skill" in prompt, prompt
        assert "${" not in prompt and "$(" not in prompt, prompt
        assert "bin/hopper" not in prompt, prompt


# B-skill-cli-path: the v0.1.1 host check found the skill's own command exiting 2 with
# "can't open file '/bin/hopper'". Codex never sets ${PLUGIN_ROOT}, and Copilot CLI puts a
# direct install (a folder, or a repo) under _direct/<a name of its own>, not */hopper.
INSTALLED = [
    ("codex", ".codex/plugins/cache/hopper/hopper/0.1.1"),
    ("copilot", ".copilot/installed-plugins/hopper/hopper"),
    ("copilot", ".copilot/installed-plugins/_direct/hopper-copilot-v0.1.1-f539ac1a"),
    ("copilot", ".copilot/installed-plugins/_direct/ramboz--hopper--hosts-copilot"),
]


def skill_command(text, args):
    """The shell command the skill gives for `next`, with other arguments."""
    line = next(x for x in text.splitlines() if " next --verbose" in x)
    return line.split(" next --verbose")[0] + " " + args


def run_skill_command(text, args, home, shell="sh"):
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONPATH", "PLUGIN_ROOT", "CODEX_HOME", "COPILOT_HOME")}
    return subprocess.run([shell, "-c", skill_command(text, args)], cwd=home,
                          env={**env, "HOME": str(home)}, capture_output=True, text=True,
                          timeout=60)


@pytest.mark.parametrize("shell", ("sh", "bash", "zsh"))
@pytest.mark.parametrize("host,where", INSTALLED)
def test_skill_command_finds_the_installed_cli(src, tmp_path, host, where, shell):
    if not shutil.which(shell):
        pytest.skip(f"no {shell} here")
    pkg = build(src, tmp_path / "out") / PKG[host]
    home = tmp_path / "a home"
    shutil.copytree(pkg, home / where)
    r = run_skill_command((pkg / SKILL[host]).read_text(), "claim --help", home, shell)
    assert r.returncode == 0, r
    assert "NNN-MM" in r.stdout


def test_skill_command_takes_the_newest_codex_version(src, tmp_path):
    pkg = build(src, tmp_path / "out") / PKG["codex"]
    home = tmp_path / "home"
    for version in ("0.9.0", "0.10.0"):
        copy = home / ".codex/plugins/cache/hopper/hopper" / version
        shutil.copytree(pkg, copy)
        (copy / "bin" / "hopper").write_text(f"print({version!r})\n")
    r = run_skill_command((pkg / SKILL["codex"]).read_text(), "", home)
    assert r.stdout.strip() == "0.10.0", r


# `python3 ""` runs the target repo's own __main__.py, or exits 1, which `claim` uses for
# "someone holds it". With no hopper installed the command must exit 2 and run nothing.
@pytest.mark.parametrize("folder_exists", (True, False))
@pytest.mark.parametrize("host,root", [("codex", ".codex/plugins/cache"),
                                       ("copilot", ".copilot/installed-plugins")])
def test_skill_command_exits_2_when_nothing_is_installed(src, tmp_path, host, root,
                                                         folder_exists):
    text = (build(src, tmp_path / "out") / PKG[host] / SKILL[host]).read_text()
    home = tmp_path / "home"
    (home / root if folder_exists else home).mkdir(parents=True)
    (home / "__main__.py").write_text("print('the target repo ran')\n")
    r = run_skill_command(text, "claim 001-02", home)
    assert r.returncode == 2 and r.stdout == "", r
    assert "hopper-not-installed" in r.stderr, r


def test_skill_command_follows_a_symlinked_plugin_folder(src, tmp_path):
    pkg = build(src, tmp_path / "out") / PKG["copilot"]
    home, real = tmp_path / "home", tmp_path / "elsewhere"
    shutil.copytree(pkg, real / "hopper" / "hopper")
    (home / ".copilot").mkdir(parents=True)
    (home / ".copilot" / "installed-plugins").symlink_to(real)
    r = run_skill_command((pkg / SKILL["copilot"]).read_text(), "claim --help", home)
    assert r.returncode == 0, r


# `copilot --plugin-dir <folder>` (in the README) installs nothing, so the lookup cannot
# see that copy: the skill says so right under its commands, not only in the wake recipe.
def test_copilot_skill_covers_plugin_dir_next_to_its_commands(src, tmp_path):
    text = (build(src, tmp_path / "out") / PKG["copilot"] / SKILL["copilot"]).read_text()
    after_commands = text.split("```")[2]
    assert "--plugin-dir" in after_commands.split("\n- ")[0], after_commands


# The same host check: the README gave no zip steps for Copilot CLI, and the Codex recipe
# did not say that a standalone automation runs hourly at most.
def test_readme_gives_zip_steps_for_every_host():
    text = (ROOT / "README.md").read_text()
    assert not [h for h in HOSTS if f"extract `hopper-{h}-vX.Y.Z.zip`" not in " ".join(text.split())]


def test_codex_recipe_states_the_shortest_interval():
    wake = " ".join((ROOT / "skills/hopper/wake/codex.md").read_text().split())
    assert "every hour" in wake and "weekly" in wake and "attached to a chat" in wake, wake


# 003-03 AC 1, from the host check (RUN-003): codex-cli cannot schedule, and the desktop
# app's runs see HOPPER_JIG/HOPPER_SERVO only when the repo's .codex/config.toml sets them.
def test_codex_recipe_names_the_app_and_its_environment(src, tmp_path):
    hosts = build(src, tmp_path / "out")
    text = (hosts / PKG["codex"] / SKILL["codex"]).read_text()
    wake = " ".join(text.split("## Waking hopper on a schedule", 1)[1].split())
    for word in ("ChatGPT desktop app", ".codex/config.toml", "[shell_environment_policy]",
                 "trusted"):
        assert word in wake, word
    (config,) = [b for b in text.split("```")[1::2] if "[shell_environment_policy]" in b]
    setting = config.split("set =", 1)[1]
    assert "HOPPER_JIG" in setting and "HOPPER_SERVO" in setting, config
    for host in ("claude", "copilot"):
        other = (hosts / PKG[host] / SKILL[host]).read_text()
        assert ".codex/config.toml" not in other
