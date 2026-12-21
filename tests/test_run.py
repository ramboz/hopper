"""Slice 001-03: hopper run --once."""

import json
import shlex
from pathlib import Path

import pytest

from conftest import git, hopper, jig_status, remote_ref, remote_refs

PASSES = Path(".hopper") / "passes.jsonl"


def run_pass(w, *args, host="claude", caps=("--budget-usd", "5"), env=None):
    host_args = ("--host", host) if host else ()
    return hopper("run", "--once", *host_args, *caps, *args, cwd=w.repo.work,
                  path_prefix=w.servo.bin, env_extra={"HOPPER_JIG": w.jig.cmd, **(env or {})})


def all_records(w):
    path = Path(w.repo.work) / PASSES
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def records(w):
    """The line each pass ends with (001-04 AC 13 adds a `started` line before it)."""
    return [r for r in all_records(w) if r["outcome"] != "started"]


def launches(w):
    return [c for c in w.servo.calls() if c[0] == "launch"]


def releases(w):
    return [c for c in w.servo.calls() if c[:2] == ["spend", "record"]]


def claims(w):
    return [line.split()[0] for line in remote_refs(w.repo.bare).splitlines()
            if line.startswith("refs/heads/hopper/")]


# AC 1: asks `ready.py launch` (never check or approve) for ready, unclaimed slices.
def test_launch_is_asked_with_target_goal_host_and_cap(world):
    world.ready("001-01")
    r = run_pass(world)
    assert r.returncode == 0, r
    target = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    assert launches(world) == [["launch", "--target", target, "--goal", "001-01",
                                "--host", "claude", "--budget-usd", "5"]]
    assert not [c for c in world.servo.calls() if c[0] in ("check", "approve")]


def test_draft_done_and_claimed_slices_are_not_offered_to_servo(world):
    world.jig.set(jig_status(("001-01", "draft"), ("001-02", "done"), ("001-03", "ready"),
                             ("001-04", "ready")))
    git("push", "-q", "origin", "main:refs/heads/hopper/001-03", cwd=world.repo.seed)
    assert run_pass(world).returncode == 0
    assert [c[4] for c in launches(world)] == ["001-04"]


# AC 2: a refused slice is skipped for the next; all refused -> recorded, exit 0.
def test_a_refused_slice_moves_on_to_the_next(world):
    world.ready("001-01", "001-02")
    world.servo.configure(**{"001-01": {"refuse": "unapproved_ready"}})
    r = run_pass(world)
    assert r.returncode == 0, r
    assert [c[4] for c in launches(world)] == ["001-01", "001-02"]
    assert claims(world) == ["refs/heads/hopper/001-02"]
    assert [h["argv"][0] for h in world.servo.hosts()] == ["claude"]
    assert records(world)[0]["slice"] == "001-02"


def test_every_slice_refused_records_each_refusal(world):
    world.ready("001-01", "001-02")
    world.servo.configure(**{"001-01": {"refuse": "unapproved_ready"},
                             "001-02": {"refuse": "spend_ceiling_exhausted"}})
    r = run_pass(world)
    assert r.returncode == 0, r
    assert claims(world) == [] and world.servo.hosts() == []
    rec = records(world)
    assert len(rec) == 1
    assert rec[0]["outcome"] == "launch-refused" and rec[0]["slice"] is None
    assert len(rec[0]["reasons"]) == 2
    assert rec[0]["reasons"][0].startswith("001-01: ready: refused (unapproved_ready)")
    assert rec[0]["reasons"][1].startswith("001-02: ready: refused (spend_ceiling_exhausted)")
    assert rec[0]["branch"] is rec[0]["command"] is rec[0]["run_id"] is rec[0]["exit"] is None


def test_nothing_ready_calls_no_servo(world):
    world.jig.set(jig_status(("001-01", "draft")))
    r = run_pass(world)
    assert r.returncode == 0, r
    assert world.servo.calls() == []
    assert records(world)[0]["outcome"] == "nothing-ready"


# AC 3: claim only after a launch command; claimed elsewhere -> nothing launched.
def test_claim_comes_after_the_launch_command(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"refuse": "unapproved_ready"}})
    run_pass(world)
    assert claims(world) == []


def test_claimed_elsewhere_launches_nothing(world):
    world.ready("001-01")
    # Another worker claims the slice while servo is preparing this pass's launch.
    other = ["git", "-C", str(world.repo.seed), "push", "-q", "origin",
             "main:refs/heads/hopper/001-01"]
    world.servo.configure(**{"001-01": {"before": [other]}})
    r = run_pass(world)
    assert r.returncode == 0, r
    assert world.servo.hosts() == []
    rec = records(world)[0]
    assert rec["outcome"] == "claimed-elsewhere" and rec["slice"] == "001-01"
    assert rec["command"] is None and rec["exit"] is None


# AC 4 and AC 12: servo's command runs as-is, prefix intact, in a worktree on the claim.
def test_the_printed_command_runs_as_is_in_a_worktree_on_the_claim_branch(world):
    world.ready("001-01")
    r = run_pass(world)
    assert r.returncode == 0, r
    (host,) = world.servo.hosts()
    assert host["argv"] == ["claude", "-p", "objective 001-01", "--max-budget-usd", "5"]
    assert host["env"] == {"PEGBOARD_UNATTENDED": "1", "PEGBOARD_RUN_ID": "run00101"}
    assert host["branch"] == "hopper/001-01"
    top = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    assert Path(host["cwd"]).resolve() != Path(top).resolve()
    assert git("rev-parse", "HEAD", cwd=host["cwd"]) == remote_ref(
        world.repo.bare, "refs/heads/hopper/001-01")


def test_hopper_adds_no_env_of_its_own(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"no_prefix": True}})
    assert run_pass(world).returncode == 0
    (host,) = world.servo.hosts()
    assert host["env"] == {}
    assert records(world)[0]["run_id"] is None


def test_an_outer_run_id_is_not_passed_on(world):
    world.ready("001-01")
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5", cwd=world.repo.work,
               path_prefix=world.servo.bin,
               env_extra={"HOPPER_JIG": world.jig.cmd, "PEGBOARD_RUN_ID": "outer"})
    assert r.returncode == 0, r
    assert world.servo.hosts()[0]["env"]["PEGBOARD_RUN_ID"] == "run00101"


# AC 5 and AC 13: one JSON line per pass, with the run id from servo's prefix.
def test_a_launched_pass_is_recorded(world):
    world.ready("001-01")
    world.servo.host_exit(3)
    r = run_pass(world)
    assert r.returncode == 0, r
    (rec,) = records(world)
    printed = launch_line(world)
    assert rec == {**rec, "v": 1, "slice": "001-01", "host": "claude", "outcome": "launched",
                   "branch": "hopper/001-01", "run_id": "run00101", "command": printed,
                   "exit": 3, "reasons": ["the run exited 3"], "publish": "not-passed",
                   "pr": None}
    assert rec["at"].endswith("Z") and "T" in rec["at"]
    assert run_pass(world).returncode == 0  # a second pass appends a second line
    assert len(records(world)) == 2


def launch_line(world):
    a = ["env", "PEGBOARD_UNATTENDED=1", "PEGBOARD_RUN_ID=run00101", "claude", "-p",
         "objective 001-01", "--max-budget-usd", "5"]
    return " ".join(shlex.quote(x) for x in a)


# AC 6: never the default branch, never a status change.
def test_a_pass_leaves_the_default_branch_and_slice_status_alone(world):
    world.ready("001-01")
    before = remote_ref(world.repo.bare, "refs/heads/main")
    tracked = git("status", "--porcelain", "--untracked-files=no", cwd=world.repo.work)
    assert run_pass(world).returncode == 0
    assert remote_ref(world.repo.bare, "refs/heads/main") == before
    assert [line.split()[0] for line in remote_refs(world.repo.bare).splitlines()] == [
        "refs/heads/hopper/001-01", "refs/heads/main"]
    assert git("status", "--porcelain", "--untracked-files=no", cwd=world.repo.work) == tracked


# AC 7: at most one slice launched per invocation.
def test_one_launch_per_pass(world):
    world.ready("001-01", "001-02", "001-03")
    assert run_pass(world).returncode == 0
    assert len(launches(world)) == 1 and len(world.servo.hosts()) == 1
    assert claims(world) == ["refs/heads/hopper/001-01"]


# AC 8: host and cap pass through; a bad host exits 2 before servo; never --allow-codex.
def test_copilot_and_credits_pass_through(world):
    world.ready("001-01")
    r = run_pass(world, host="copilot", caps=("--credits", "40"))
    assert r.returncode == 0, r
    assert launches(world)[0][-4:] == ["--host", "copilot", "--credits", "40"]
    assert world.servo.hosts()[0]["argv"][0] == "copilot"


@pytest.mark.parametrize("host", ["vscode", "Claude", ""])
def test_unknown_host_exits_2_before_servo(world, host):
    world.ready("001-01")
    r = run_pass(world, "--host", host, host=None)
    assert r.returncode == 2, r
    assert world.servo.calls() == [] and claims(world) == []


def test_never_allow_codex(world):
    world.ready("001-01")
    run_pass(world, host="codex", caps=())
    assert all("--allow-codex" not in c for c in world.servo.calls())


# AC 9: servo's Codex refusal printed as-is, recorded, exit 2, no other slice tried.
def test_codex_refusal_stops_the_pass(world):
    world.ready("001-01", "001-02")
    r = run_pass(world, host="codex", caps=())
    assert r.returncode == 2, r
    assert ("ready: refused (codex_refused): unattended Codex has no native spend cap; "
            "pass --allow-codex only for an attended run") in r.stderr
    assert len(launches(world)) == 1
    assert claims(world) == [] and world.servo.hosts() == []
    rec = records(world)[0]
    assert rec["outcome"] == "launch-refused" and rec["slice"] == "001-01"
    assert rec["reasons"] == ["001-01: ready: refused (codex_refused): unattended Codex "
                              "has no native spend cap; pass --allow-codex only for an "
                              "attended run"]


# AC 11: a launch command not run releases its reservation.
def test_claimed_elsewhere_releases_the_reservation(world):
    world.ready("001-01")
    other = ["git", "-C", str(world.repo.seed), "push", "-q", "origin",
             "main:refs/heads/hopper/001-01"]
    world.servo.configure(**{"001-01": {"before": [other]}})
    run_pass(world)
    target = git("rev-parse", "--show-toplevel", cwd=world.repo.work)
    assert releases(world) == [["spend", "record", "--target", target, "--run", "run00101",
                                "--usd", "0"]]
    assert world.servo.ledger()["run00101"]["settled"] == 0.0


def test_a_copilot_release_is_in_credits(world):
    world.ready("001-01")
    other = ["git", "-C", str(world.repo.seed), "push", "-q", "origin",
             "main:refs/heads/hopper/001-01"]
    world.servo.configure(**{"001-01": {"before": [other]}})
    run_pass(world, host="copilot", caps=("--credits", "40"))
    assert releases(world)[0][-2:] == ["--credits", "0"]


def test_a_failed_claim_push_releases_and_exits_2(world):
    world.ready("001-01")
    hook = world.repo.bare / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'no hopper branches here' >&2\nexit 1\n")
    hook.chmod(0o755)
    r = run_pass(world)
    assert r.returncode == 2, r
    assert world.servo.hosts() == []
    assert [c[5] for c in releases(world)] == ["run00101"]
    rec = records(world)[0]
    assert rec["outcome"] == "claim-failed" and rec["slice"] == "001-01"
    assert rec["reasons"] and rec["exit"] is None


def test_a_launched_run_is_not_released(world):
    world.ready("001-01")
    assert run_pass(world).returncode == 0
    assert releases(world) == []
    assert world.servo.ledger()["run00101"]["settled"] is None


# Errors before any servo call exit 2 and change nothing.
def test_jig_failure_exits_2(world):
    world.jig.set("EXIT:4")
    r = run_pass(world)
    assert r.returncode == 2, r
    assert world.servo.calls() == [] and claims(world) == []


# B-multiline-launch-command: servo v1.0.0-beta.3 puts the slice text in the prompt, so
# its launch line spans several lines (found by a real pass, 2026-12-19).
OBJECTIVE = ("Build jig slice 001-01 (docs/specs/001-x/slice-001-01.md). Its acceptance "
             "criteria are the contract.\n\n# 001-01: Subtract\n\n## Acceptance Criteria"
             "\n\n1. it's `calc.subtract(5, 3)` == 2.\n")


def test_a_multi_line_launch_command_runs_whole(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"objective": OBJECTIVE}})
    r = run_pass(world)
    assert r.returncode == 0, r
    (host,) = world.servo.hosts()
    assert host["argv"] == ["claude", "-p", OBJECTIVE, "--max-budget-usd", "5"]
    assert host["env"]["PEGBOARD_RUN_ID"] == "run00101"
    rec = records(world)[0]
    assert rec["outcome"] == "launched" and rec["run_id"] == "run00101"
    assert shlex.split(rec["command"])[3:] == host["argv"]


def test_an_unparseable_launch_command_releases_and_exits_2(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {
        "raw": "env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=run00101 claude -p 'unclosed"}})
    r = run_pass(world)
    assert r.returncode == 2, r
    assert "Traceback" not in r.stderr
    assert world.servo.hosts() == [] and claims(world) == []
    assert [c[5] for c in releases(world)] == ["run00101"]
    rec = records(world)[0]
    assert rec["outcome"] == "launch-failed" and rec["run_id"] == "run00101"


# B-blank-hopper-jig, the same pattern in $HOPPER_SERVO.
def test_blank_hopper_servo_means_the_default(world):
    world.ready("001-01")
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5", cwd=world.repo.work,
               path_prefix=world.servo.bin,
               env_extra={"HOPPER_JIG": world.jig.cmd, "HOPPER_SERVO": "  "})
    assert r.returncode == 0, r
    assert len(launches(world)) == 1


def test_malformed_hopper_servo_exits_2(world):
    world.ready("001-01")
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5", cwd=world.repo.work,
               path_prefix=world.servo.bin,
               env_extra={"HOPPER_JIG": world.jig.cmd, "HOPPER_SERVO": "ready.py 'x"})
    assert r.returncode == 2, r
    assert "Traceback" not in r.stderr
    assert "HOPPER_SERVO" in r.stderr
    assert world.servo.calls() == [] and claims(world) == []


# B-worker-env (issue 5): the worker got the caller's whole environment, including another
# agent session's account details and tokens.
CAPS = {"claude": ("--budget-usd", "5"), "copilot": ("--credits", "40")}
SECRETS = {"MADE_UP_SECRET": "made-up", "GH_TOKEN": "made-up", "ANTHROPIC_API_KEY": "made-up",
           "CLAUDE_CODE_SESSION_ID": "outer", "THRESHOLD": "0"}


@pytest.mark.parametrize("host", ["claude", "copilot"])
def test_the_callers_other_variables_do_not_reach_the_worker(world, host):
    world.ready("001-01")
    r = run_pass(world, host=host, caps=CAPS[host], env=SECRETS)
    assert r.returncode == 0, r
    (seen,) = world.servo.hosts()
    assert not set(SECRETS) & set(seen["names"])
    assert seen["env"] == {"PEGBOARD_UNATTENDED": "1", "PEGBOARD_RUN_ID": "run00101"}


BASICS = {"USER": "u", "LOGNAME": "u", "SHELL": "/bin/sh", "LANG": "C", "LC_ALL": "C",
          "LC_CTYPE": "C", "SSH_AUTH_SOCK": "/nowhere", "XDG_CONFIG_HOME": "/nowhere",
          "GH_CONFIG_DIR": "/nowhere", "DBUS_SESSION_BUS_ADDRESS": "x",
          "SERVO_LEDGER": "/nowhere", "SERVO_GATE_TIMEOUT": "25", "SERVO_CHECK_TIMEOUT": "120"}
SIGN_IN = {"claude": {"CLAUDE_CONFIG_DIR"},
           "copilot": {"COPILOT_HOME", "COPILOT_GH_HOST", "GH_HOST"}}


@pytest.mark.parametrize("host,other", [("claude", "copilot"), ("copilot", "claude")])
def test_the_worker_gets_the_basics_and_where_its_host_signs_in(world, host, other):
    world.ready("001-01")
    env = {**BASICS, "HOME": str(world.repo.tmp), "TMPDIR": str(world.repo.tmp),
           **{name: "x" for name in SIGN_IN[host] | SIGN_IN[other]}}
    r = run_pass(world, host=host, caps=CAPS[host], env=env)
    assert r.returncode == 0, r
    names = set(world.servo.hosts()[0]["names"])
    assert {*BASICS, "HOME", "TMPDIR", "PATH"} | SIGN_IN[host] <= names
    assert not SIGN_IN[other] & names


def test_the_workers_git_commits_as_the_user(world):
    world.ready("001-01")
    world.servo.host_actions("commit")
    (world.repo.tmp / ".gitconfig").write_text("[user]\n name = Own Er\n email = o@example.com\n")
    r = run_pass(world, env={"HOME": str(world.repo.tmp), "HOPPER_PASS_ENV": ""})
    assert r.returncode == 0, r
    assert records(world)[0]["exit"] == 0
    assert git("log", "-1", "--format=%an %s", "hopper/001-01",
               cwd=world.repo.work) == "Own Er feat(calc): the work"


def test_the_owner_can_pass_more_variables_by_name(world):
    world.ready("001-01")
    r = run_pass(world, env={**SECRETS, "HOPPER_PASS_ENV": "GH_TOKEN, THRESHOLD NOT_SET_ANYWHERE"})
    assert r.returncode == 0, r
    names = set(world.servo.hosts()[0]["names"])
    assert {"GH_TOKEN", "THRESHOLD"} <= names
    assert not {"MADE_UP_SECRET", "ANTHROPIC_API_KEY", "NOT_SET_ANYWHERE"} & names
    assert "not passed: name 3 of 3" in r.stderr
    assert "NOT_SET_ANYWHERE" not in r.stderr  # it may be a token's value, not a name


def test_a_malformed_hopper_pass_env_exits_2_without_repeating_it(world):
    world.ready("001-01")
    r = run_pass(world, env={"HOPPER_PASS_ENV": "GH_TOKEN=made-up-value"})
    assert r.returncode == 2, r
    assert "HOPPER_PASS_ENV" in r.stderr and "made-up-value" not in r.stderr + r.stdout
    assert world.servo.calls() == [] and claims(world) == []
