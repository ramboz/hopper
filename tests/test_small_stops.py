"""Slice 006-03: a cancelled check is started again, and `status` says what is missing."""

import json
import shutil

import pytest
from conftest import git

from hopper import worker

NO_VERDICT = ["cancelled", "timed_out", "startup_failure", "stale"]
# The job 41 ended as `HOW`. After it was asked to run again, GitHub shows only that one LATE more times, and then also 42.
AGAIN = '''
asked = [n for n, c in enumerate(data["calls"]) if c[1].endswith("/rerun")]
if "check-runs" in path:
    runs = [{**answer["check_runs"][0], "id": 41, "conclusion": "HOW"}]
    if asked and sum("check-runs" in c[1] for c in data["calls"][asked[0]:]) > LATE:
        runs.append({**runs[0], "id": 42, "conclusion": "THEN"})
    answer["check_runs"] = runs
'''


def checks(world, how="cancelled", then="success", late=0, more=""):
    world.gh(AGAIN.replace("HOW", how).replace("THEN", then).replace("LATE", str(late)) + more)


def reruns(world):
    return [(c[0], c[1].split("/actions/")[1]) for c in world.github["calls"] if c[1].endswith("/rerun")]


def asked_about(world):
    return sum("check-runs" in c[1] for c in world.github["calls"])


ONCE = [("POST", "jobs/41/rerun")]


def reviews(world):
    return [c for c in world.lines("servo-calls.jsonl") if "review" in c]


# 1. and 3.
@pytest.mark.parametrize("how", NO_VERDICT)
def test_a_check_without_a_verdict_is_started_again(ready, how):
    checks(ready, how, late=2)  # GitHub shows only the old one for a moment
    out = ready.run()
    assert reruns(ready) == ONCE and f"ended as `{how}`" in out and "again" in out
    assert ready.events("ready") and len(ready.lines()) == 1 and not ready.events("failed", "waits")


def test_the_new_run_may_fail(ready):
    checks(ready, then="failure", more="if 'jobs/42/logs' in path: answer = '2026-12-01T10:00:00Z FAILED    the new one\\n'")
    ready.run()
    assert "the new one" in ready.events("failed")[0]["reason"] and reruns(ready)[0] == ONCE[0]


def test_it_waits_for_the_new_run_to_end(ready):
    checks(ready, then="success", more='''
if "check-runs" in path and len(answer["check_runs"]) == 2 and sum("check-runs" in c[1] for c in data["calls"]) < 4:
    answer["check_runs"][1]["conclusion"] = None''')
    ready.run()
    assert asked_about(ready) >= 4 and ready.events("ready") and reruns(ready) == ONCE


# 2. Once for a commit.
def test_without_a_verdict_again_hopper_stops_waiting(ready):
    checks(ready, then="timed_out")
    out = ready.run()
    assert "ended as `timed_out`, which is no verdict: start it again on GitHub" in out and reruns(ready) == ONCE
    assert "ended as `timed_out`" in ready.run()
    assert reruns(ready) == ONCE and len(ready.lines()) == 1 and not ready.events("failed", "ready")
    checks(ready, "success")  # the owner has started it again
    ready.run()
    assert ready.events("ready")


def test_if_github_refuses_hopper_says_what_to_do(ready):
    checks(ready, late=99, more="if path.endswith('/rerun'): refuse('Resource not accessible (HTTP 403)')")
    out = ready.run()
    assert "Resource not accessible" in out and "start it again on GitHub, then `hopper run`" in out
    before = asked_about(ready)
    assert "ended as `cancelled`, which is no verdict" in ready.run()
    assert asked_about(ready) == before + 1 and reruns(ready) == ONCE  # it doesn't wait for what was never started


def test_a_run_that_never_shows_up_is_not_waited_for_forever(ready):
    checks(ready, late=99)
    out = ready.run()
    assert "hasn't started the job `servo` again" in out and "start it again on GitHub" in out and reruns(ready) == ONCE
    before = asked_about(ready)
    ready.run()
    assert asked_about(ready) == before + 1 and reruns(ready) == ONCE and not ready.events("ready")


@pytest.mark.parametrize("how", ["skipped", "neutral", "action_required"])
def test_others_without_a_verdict_are_not_started_again(ready, how):
    checks(ready, how)
    assert f"ended as `{how}`, which is no verdict" in ready.run()
    assert not reruns(ready)


KILL = '''
if path.endswith("/rerun") and not (here / "once").exists():
    (here / "once").touch()
    REACHED
    os.kill(os.getppid(), 9)
    os._exit(1)
'''


@pytest.mark.parametrize("reached", [True, False])
def test_it_asks_once_also_after_a_kill(ready, reached):
    """Killed as it asks. Whether GitHub got it or not, the next run doesn't ask again."""
    checks(ready, late=1 if reached else 99, more="import os\n" + KILL.replace("REACHED", "save()"))
    ready.start("run").communicate(timeout=60)
    out = ready.run()
    assert reruns(ready) == ONCE and len(ready.lines()) == 1
    assert bool(ready.events("ready")) is reached and ("hasn't started the job `servo` again" in out) is not reached


def test_a_check_that_was_started_again_after_it_passed(ready):
    ready.servo("if 'review' in given: code = 2; answer.update(verdict='unknown', why='not now')")
    ready.run()
    assert ready.events("checked")
    ready.servo("")
    checks(ready, late=1)
    ready.run()
    assert ready.events("ready") and reruns(ready) == ONCE and len(reviews(ready)) == 2 and len(ready.lines()) == 1


def test_the_log_keeps_to_its_kinds_of_line(ready):
    """gauge reads the log, and reports a kind that it doesn't know as a strange line."""
    checks(ready)
    ready.run()
    assert [e["what"] for e in ready.log] == ["claim", "start", "end", "taken", "pr", "pr", "checked", "start", "end", "reviewed", "ready"]
    first, second = ready.events("pr")
    assert second["rerun"] == {ready.tip("hopper/001-01"): 41} and (second["pr"], second["pull"]) == (first["pr"], first["pull"])


# 4. `status` says what is missing, as `run` would.
def said(out):
    return out.split("hopper stops: ")[1].strip().splitlines()[0]


@pytest.mark.parametrize("env", [{"HOPPER_SERVO": "/no/servo"}, {"HOPPER_SERVO": "no-such-servo"}, {"HOPPER_JIG": "/no/jig"}])
def test_status_names_what_is_missing_as_run_does(ready, env):
    words = said(ready.run(code=2, **env))
    before = (ready.log, ready.claims, ready.github, git("status", "--porcelain", cwd=ready.work))
    out = ready.run("status", **env)
    data = json.loads(ready.run("status", "--json", **env))
    assert words in out.splitlines() and "next slice: 001-01, A discount" in out and "used today: " in out
    assert data["missing"] == [words] and data["next"] == "001-01"
    assert (ready.log, ready.claims, ready.github, git("status", "--porcelain", cwd=ready.work)) == before


def test_status_names_both_and_runs_neither(ready):
    ready.servo("(here / 'ran').touch()")
    assert json.loads(ready.run("status", "--json"))["missing"] == []
    data = json.loads(ready.run("status", "--json", HOPPER_SERVO="/no/servo", HOPPER_JIG="/no/jig"))
    assert len(data["missing"]) == 2 and "jig, version 3" in data["missing"][0] and "/no/servo" in data["missing"][1]
    assert not (ready.bin / "ran").exists() and not ready.lines("servo-calls.jsonl")

@pytest.mark.parametrize("words", [" ", "servo 'x"])
def test_a_setting_that_names_no_command(ready, words):
    out = ready.run("status", HOPPER_SERVO=words)
    assert "next slice: 001-01" in out and ("HOPPER_SERVO" in out) == ("'" in words)


def test_a_command_named_from_the_current_folder(ready):
    (ready.work / "my-servo").symlink_to(ready.bin / "servo")
    assert "waiting for the owner" in ready.run(HOPPER_SERVO="./my-servo")



# 5. Where Claude Code keeps its plugins.
def install(folder, path):
    (path / ".claude-plugin").mkdir(parents=True)
    (path / ".claude-plugin/plugin.json").write_text('{"name": "jig-lean"}')
    (folder / "plugins").mkdir(parents=True)
    entry = {"installPath": str(path), "lastUpdated": "2026-12-01T00:00:00.000Z"}
    (folder / "plugins/installed_plugins.json").write_text(json.dumps({"plugins": {"jig-lean@a": [entry]}}))


def test_the_plugin_is_looked_for_where_claude_config_dir_points(tmp_path, monkeypatch):
    monkeypatch.delenv("HOPPER_JIG", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    install(tmp_path / "home/.claude", tmp_path / "usual")
    install(tmp_path / "config", tmp_path / "other")
    assert worker.find_plugin() == tmp_path / "usual"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "")
    assert worker.find_plugin() == tmp_path / "usual"
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    assert worker.find_plugin() == tmp_path / "other"
    monkeypatch.setenv("HOPPER_JIG", str(tmp_path / "usual"))  # it still comes first
    assert worker.find_plugin() == tmp_path / "usual"


def test_servo_from_a_plugin_when_the_config_folder_is_named_from_the_current_one(ready):
    folder = ready.work.parent / "config/plugins/servo"
    (folder / ".claude-plugin").mkdir(parents=True)
    (folder / ".claude-plugin/plugin.json").write_text('{"name": "servo", "version": "1.0.0"}')
    (folder / "bin").mkdir()
    (folder / "bin/servo").write_text(f'#!/bin/sh\nexec "{ready.bin}/stand-in" "$@"\n')
    (folder / "bin/servo").chmod(0o755)
    (ready.bin / "servo").rename(ready.bin / "stand-in")  # out of the PATH
    listed = {"servo@servo": [{"installPath": "../config/plugins/servo", "lastUpdated": "2026-12-01T00:00:00.000Z"}]}
    (folder.parent / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": listed}))
    rest = [x for x in ready.env["PATH"].split(":") if not shutil.which("servo", path=x)]  # this computer may have one too
    (ready.tmp / "git-only").mkdir()
    (ready.tmp / "git-only/git").symlink_to(shutil.which("git"))  # it may lie in the same folder as that servo
    rest.append(str(ready.tmp / "git-only"))
    assert "waiting for the owner" in ready.run(HOPPER_SERVO="", CLAUDE_CONFIG_DIR="../config", PATH=":".join(rest))
