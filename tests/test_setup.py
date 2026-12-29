"""The skill `setup`: its files, and prove.py, which tries a project's settings before anybody relies on them."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import GIT, HOPPER, REVIEW, ROOT, SERVO, git

from hopper import project

SKILL = ROOT / "skills/setup"
TEST = "test -f pretend.txt\n"

# As `servo check` answers: the acceptance test is run as a shell script, by `run_tests`. `--static` refuses a servo.json without checks.
SERVO_STAND_IN = '''
import json, pathlib, subprocess, sys, tempfile
args = sys.argv[1:]
assert args[:4] == ["check", "--json", "--base", "plan"], args
head = args[args.index("--head") + 1]
folder = tempfile.mkdtemp()
subprocess.run(f"git archive {head} | tar -x -C {folder}", shell=True, check=True)
rules = json.loads(pathlib.Path(folder, "servo.json").read_text())
reasons = [] if rules.get("checks") else ["FAILED    servo.json is not valid"]
if not reasons and "--static" not in args:
    name = "acceptance/test_999_01.sh"
    command = rules["run_tests"].replace("{files}", name).replace("{report}", "/dev/null")
    if subprocess.run(command, shell=True, cwd=folder, stdout=2).returncode:
        reasons = [f"FAILED    {name} (slice 999-01): 1 of 1 tests failed: a"]
    for key, command in rules["checks"].items():
        if (done := subprocess.run(command, shell=True, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)).returncode:
            reasons += [f"FAILED    check {key}: {done.stdout}"]
print(json.dumps({"reasons": reasons}))
print(*reasons, file=sys.stderr)
sys.exit(1 if reasons else 3 if "--static" in args else 0)
'''

# As Claude Code does with a model: it asks, runs the command that it gets, and asks again. `walls.py` beside it may break something.
CLAUDE = '''
import json, os, subprocess, sys, urllib.request
messages = [{"role": "user", "content": sys.stdin.read()}]
while True:
    asked = json.dumps({"model": "m", "tools": [{"name": "Bash"}], "messages": messages}).encode()
    with urllib.request.urlopen(urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages", asked)) as answer:
        events = [json.loads(line[6:]) for line in answer.read().decode().splitlines() if line.startswith("data: ")]
    delta = next(e["delta"] for e in events if e["type"] == "content_block_delta")
    if delta["type"] != "input_json_delta":
        break
    local = json.loads(sys.argv[sys.argv.index("--settings") + 1])["sandbox"]["network"]["allowLocalBinding"]
    env = {**os.environ, "BEHIND_WALLS": "1", "LOCAL_BINDING": str(local)}
    subprocess.run(["/bin/sh", "-c", json.loads(delta["partial_json"])["command"]], env=env)
    messages += [{"role": "assistant", "content": ""}, {"role": "user", "content": ""}]
'''


@pytest.fixture
def prove(tmp_path):
    """Run prove.py on a project with these settings. Returns the exit code and what it printed."""
    top, bin_ = tmp_path / "project", tmp_path / "bin"
    bin_.mkdir()
    for name, text in (("claude", CLAUDE), ("servo", SERVO_STAND_IN)):
        (bin_ / name).write_text(f"#!{sys.executable}\n{text}")
        (bin_ / name).chmod(0o755)
    (bin_ / "lsof").symlink_to("/usr/bin/true")
    (tmp_path / "plugin/.claude-plugin").mkdir(parents=True)
    (tmp_path / "plugin/.claude-plugin/plugin.json").write_text('{"name": "jig-lean"}')
    (tmp_path / "pretend.sh").write_text(TEST)
    git("init", "-q", "-b", "trunk", str(top), cwd=tmp_path)  # not every default branch is called main
    git("commit", "-q", "--allow-empty", "-m", "the project", cwd=top)
    git("checkout", "-q", "-b", "setup/hopper", cwd=top)
    env = {**os.environ, **GIT, "PATH": f"{bin_}:{os.environ['PATH']}", "HOPPER_SERVO": str(bin_ / "servo"), "HOPPER_JIG": str(tmp_path / "plugin")}

    def run(servo=None, hopper=None):
        files = {"servo.json": {**SERVO, "run_tests": "sh {files} # {report}", **(servo or {})}, "hopper.json": {**HOPPER, **(hopper or {})}}
        for name, what in files.items():
            (top / name).write_text(json.dumps(what))
        git("add", "-A", cwd=top)
        git("commit", "-qm", "set up", cwd=top)
        before = git("for-each-ref", cwd=top)
        done = subprocess.run([sys.executable, str(SKILL / "prove.py"), "setup/hopper", "acceptance/test_999_01.sh", str(tmp_path / "pretend.sh")],
                              cwd=top, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
        assert "Traceback" not in done.stdout, done.stdout
        assert (git("for-each-ref", cwd=top), git("status", "--porcelain", cwd=top)) == (before, "")  # the project is as it was
        return done.returncode, done.stdout
    return run


def test_good_settings_pass(prove):
    code, said = prove(hopper={"setup": "true"})
    assert code == 0 and "All is well." in said and "WRONG" not in said, said
    assert "behind the walls: check unit" in said and "behind the walls: the acceptance test" in said


def test_the_pretend_slice_has_a_spec_like_a_real_one(prove):
    """A project may check its own plans, such as that every folder in docs/specs has a spec.md with a status."""
    checks = {"plans": 'for d in docs/specs/*/; do grep -q "^status: ready$" "$d/spec.md" || exit 1; done'}
    code, said = prove(servo={"checks": checks}, hopper={"setup": "true"})
    assert code == 0, said


def test_it_says_what_it_is_doing_and_how_long_each_part_took(prove):
    """The tests run three times, and a slow suite must not look like one that hangs."""
    slow = "behind the walls: check slow"
    code, said = prove(servo={"checks": {"slow": 'test -z "$BEHIND_WALLS" || sleep 2', "quick": "true"}}, hopper={"setup": "true"})
    assert code == 0, said
    lines = said.splitlines()
    ends = [n for n, line in enumerate(lines) if line.startswith("ok") and re.search(r"\(\d+ s\)$", line)]
    assert len(ends) == 6 and all(lines[n - 1].startswith("...") for n in ends[:3]), said  # servo twice, `setup`, two checks, the acceptance test
    took = next(line for line in lines if line.startswith("ok") and slow in line)
    assert 2 <= int(took.split("(")[1].split()[0]) < 10 and lines.index(f"...    {slow}") < lines.index(took), said


def test_nothing_takes_less_than_no_time():
    """Linux stamps a file with a clock that can be a little behind, so a quick check seemed to end before it began."""
    code = f"import sys; sys.path.insert(0, {str(SKILL)!r}); import prove; prove.tell(True, 'quick', seconds=-0.003)"
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout == "ok     quick (0 s)\n"


def test_a_command_that_never_ends_is_told_from_one_that_never_ran(prove):
    code, said = prove(servo={"checks": {"unit": 'test -z "$BEHIND_WALLS" || kill -9 $PPID'}})
    assert code == 1 and "No check may look" not in said and "it did not end" in said and "10 minutes" in said and "it did not run" not in said, said


@pytest.mark.parametrize("more, reason", [
    ({"hopper": {"model": "sonnet"}}, "hopper.json: `model` has to be a full model name"),
    ({"servo": {"checks": {}}}, "servo can work with servo.json"),
    ({"servo": {"workers": []}}, "servo.json names `hopper/**`"),
    ({"servo": {"run_tests": "true {files} {report}"}}, "servo refuses a slice whose acceptance test fails"),
    ({"servo": {"run_tests": "false {files} {report}"}}, "servo passes a finished slice"),
    ({"servo": {"checks": {"unit": "for test in acceptance/*; do sh $test || exit 1; done"}}}, "No check may look into acceptance/"),
    ({"hopper": {"max_usd_per_day": 1.5}}, "`max_usd_per_day` has to be at least `max_usd`"),
    ({"servo": {"review": {**REVIEW, "max_usd": 6}}}, "`max_usd_per_day` has to be at least `max_usd`"),
    ({"hopper": {"escalate": {"model": "claude-opus-5-6", "max_usd": 11}}}, "`max_usd_per_day` has to be at least `max_usd`, also that of `escalate`"),
    ({"hopper": {"escalate": {"model": "claude-opus-5-6", "max_usd": 3}}, "servo": {"review": REVIEW}}, "`rounds` of the review in servo.json has to be"),
    ({"hopper": {"escalate": {"model": "opus", "max_usd": 3}}}, "`escalate.model` has to be a full model name"),
    ({"servo": {"owners": ["the login that `gh api user --jq .login` prints"], "review": REVIEW}}, "`owners` in servo.json has to name a GitHub login"),
    ({"servo": {"owners": ["bob", "your-login"], "review": REVIEW}}, "`owners` in servo.json has to name a GitHub login"),
    ({"servo": {"owners": [], "review": REVIEW}}, "`owners` in servo.json has to name a GitHub login"),
    ({"hopper": {"setup": "echo no such package >&2; false"}}, "no such package"),
    ({"hopper": {"setup": "mkdir lib && touch lib/x"}}, "?? lib/"),
    ({"servo": {"checks": {"port": "test -z \"$BEHIND_WALLS\" || { echo no port here; false; }"}}}, "| no port here"),
])
def test_what_is_wrong_is_said(prove, more, reason):
    code, said = prove(**more)
    assert code == 1 and "All is well." not in said, said
    assert reason in said and "WRONG" in said, said


# Slice 006-04: tests that start a server.
@pytest.mark.parametrize("local", [True, False])
def test_the_checks_behind_the_walls_run_with_the_projects_setting(prove, local):
    command = f'test -z "$BEHIND_WALLS" || test "$LOCAL_BINDING" = {local}'
    code, said = prove(servo={"checks": {"unit": command}}, hopper={"local_servers": local, "setup": "true"})
    assert code == 0 and "`local_servers`" not in said, said


@pytest.mark.parametrize("local", [True, False])
def test_a_check_that_fails_behind_the_walls_names_the_setting_if_it_is_off(prove, local):
    command = 'test -z "$BEHIND_WALLS" || { echo no port here; false; }'
    code, said = prove(servo={"checks": {"port": command}}, hopper={"local_servers": local})
    assert code == 1 and "| no port here" in said, said
    assert ("if the tests start a server, look at `local_servers` in hopper.json" in said) is not local, said


def test_a_check_that_fails_outside_the_walls_does_not(prove):
    code, said = prove(servo={"checks": {"unit": "false"}})
    assert code == 1 and "`local_servers`" not in said.split("behind the walls")[0], said


def test_the_skills_settings_are_ones_that_hopper_takes():
    blocks = [json.loads(b.split("```")[0]) for b in (SKILL / "SKILL.md").read_text().split("```json\n")[1:]]
    servo, hopper = blocks
    wanted = project.settings(json.dumps(hopper))
    assert (wanted["model"], wanted["max_usd"], wanted["escalate"]) == ("claude-sonnet-5-6", 1.5, {"model": "claude-opus-5-6", "max_usd": 3})
    assert wanted["merge"] == "owner" and servo["review"] == {"model": "claude-sonnet-5-6", "max_usd": 0.5, "rounds": 4}
    project.check_limit(wanted, *project.review_rules(json.dumps(servo))[:2])
    worst = 2 * (wanted["max_usd"] + wanted["escalate"]["max_usd"]) + 4 * 2 * servo["review"]["max_usd"]
    assert f"a slice costs at most ${worst:.0f}" in (SKILL / "SKILL.md").read_text()
    assert "hopper/**" in servo["workers"] and servo["owners"]


def test_setup_runs_nothing_that_a_worker_may_have_changed():
    """It runs outside the walls. `-I` keeps Python from taking the project's venv.py, and no worker may change the rest."""
    text = (SKILL / "SKILL.md").read_text()
    servo = json.loads(text.split("```json\n")[1].split("```")[0])
    for command in [servo["setup"], *text.split("With uv:\n")[1].split("`")[1:2]]:
        assert "-m venv" in command and "-m pip" in command and command.count(" -m ") == command.count(" -I -m ")
    assert {".venv", "setup.py", "**/pyproject.toml", "**/setup.cfg"} <= set(servo["owner_files"])
    assert "`node_modules`" in text and "`binding.gyp`" in text


def test_no_worker_may_add_what_python_loads_before_the_tests():
    """Tried with `pip install -e .`: each of these in `src/` could stand in for the test runner."""
    servo = json.loads((SKILL / "SKILL.md").read_text().split("```json\n")[1].split("```")[0])
    assert {"**/sitecustomize.py", "**/*.dist-info/**", "**/*.egg-info/**"} <= set(servo["owner_files"])


def test_no_worker_may_change_what_claude_code_loads():
    """hopper refuses these from a worker. If main moves a file there that the worker changed, only servo sees it, and only if they are named."""
    servo = json.loads((SKILL / "SKILL.md").read_text().split("```json\n")[1].split("```")[0])
    assert {"**/.claude/**", "**/.mcp.json"} <= set(servo["owner_files"])


def test_no_worker_may_change_how_the_tests_run_from_a_subfolder():
    """The settings nearest to a test win: with a new `tests/pytest.ini` or `src/ruff.toml`, a check that fails could pass."""
    shown = json.loads((SKILL / "SKILL.md").read_text().split("```json\n")[1].split("```")[0])
    ours = json.loads((SKILL.parents[1] / "servo.json").read_text())
    names = ("conftest.py", "pyproject.toml", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "setup.cfg", "tox.ini", "ruff.toml",
             ".ruff.toml", "pyvenv.cfg", ".ignore")
    for servo in (shown, ours):
        assert {f"**/{name}" for name in names} <= set(servo["owner_files"])


def test_ruff_in_the_example_reads_what_git_ignores():
    """A `.gitignore` in any folder would have ruff leave a file out, and a worker may change that file."""
    text = (SKILL / "SKILL.md").read_text()
    lint = json.loads(text.split("```json\n")[1].split("```")[0])["checks"]["lint"]
    assert lint == ".venv/bin/ruff check --no-respect-gitignore . --extend-exclude acceptance"
    said = text.split("- **`owner_files`**")[1].split("\n- **")[0]
    for name in ("`pyvenv.cfg`", "`.ignore`", "`.gitignore`", "`--no-respect-gitignore`", "`extend-exclude`"):
        assert name in said, name


def test_the_job_that_runs_the_projects_code_has_no_right_to_write():
    text = (SKILL / "servo.yml").read_text()
    servo, unclaimed = text.split("  servo-tests-and-rules:\n")[1].split("  unclaimed:")
    assert "permissions: {}" in text and "write" not in servo and "statuses: write" in unclaimed
    assert "pull_request_target" not in text and "secrets" not in text


def test_a_late_event_for_an_old_commit_doesnt_cancel_the_check_of_the_new_one():
    """GitHub may deliver the edit of a title after the push that followed it. In one group, the old commit's run would end the new one's."""
    group = (SKILL / "servo.yml").read_text().split("concurrency:\n")[1].split("group: ")[1].split("\n")[0]
    assert "pull_request.number" in group and "pull_request.head.sha" in group


def test_the_branch_rules_let_nobody_around_them():
    rules = json.loads((SKILL / "ruleset.json").read_text())
    checks = next(r["parameters"] for r in rules["rules"] if r["type"] == "required_status_checks")
    assert rules["conditions"]["ref_name"]["include"] == ["~DEFAULT_BRANCH"]  # whatever its name
    assert rules["bypass_actors"] == [] and checks["strict_required_status_checks_policy"]
    assert [c["context"] for c in checks["required_status_checks"]] == ["servo-tests-and-rules", "servo-code-review"]


def test_the_claude_package_has_all_of_the_skill():
    package = ROOT / "hosts/claude/skills/setup"
    assert {p.name: p.read_bytes() for p in package.iterdir() if p.is_file()} == {p.name: p.read_bytes() for p in SKILL.iterdir() if p.is_file()}
    text = (SKILL / "SKILL.md").read_text()
    for name in ("prove.py", "servo.yml", "ruleset.json"):
        assert "${CLAUDE_PLUGIN_ROOT}/skills/setup/" + name in text
        assert Path(package, name).is_file()


def test_no_command_the_skill_recommends_runs_pytest_as_a_module():
    """`python -m pytest` looks in the project's folder first, so a new `pluggy.py` there can report every test as passed."""
    text = (SKILL / "SKILL.md").read_text()
    servo = json.loads(text.split("```json\n")[1].split("```")[0])
    assert all(c.startswith(".venv/bin/") for c in (servo["checks"]["unit"], servo["run_tests"]))
    blocks = text.split("```")[1::2]
    cells = [x for line in text.splitlines() if line.startswith("|") for x in line.split("`")[1::2]]
    assert not [c for c in [*blocks, *cells] if "-m pytest" in c]
    assert 'pythonpath = ["."]' in text


def test_no_command_of_the_skill_takes_the_default_branch_for_main():
    text = (SKILL / "SKILL.md").read_text()
    code = [*text.split("```")[1::2], *re.sub(r"```.*?```", "", text, flags=re.S).split("`")[1::2]]
    assert not [c for c in code if re.search(r"\bmain\b", c)] and "branches/MAIN/protection" in text
    assert not re.search(r"\bmain\b", (SKILL / "servo.yml").read_text())
