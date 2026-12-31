"""Slice 004-04: all of them, and what is going on."""

import json
import re
import signal
import sys
import time
from pathlib import Path

import pytest
from conftest import REVIEW, ROOT, SERVO, a_slice, git

FAILS = "slice_id = re.search(r'slice (\\d+-\\d+)', prompt)[1]\nif slice_id == '001-01': write('servo.json', '{}')\n"


def ends(out):
    """The last line on each slice."""
    return {m[1]: m[2] for m in re.finditer(r"^\d\d:\d\d:\d\d (\d+-\d+): (.*)$", out, re.M)}


# 1. One after the other.
def test_all_with_auto(ready):
    ready.setting(merge="auto")
    ready.plan({"001-02": a_slice(needs="001-01"), "001-03": a_slice(needs="001-02"), "001-04": a_slice(needs="001-05"), "001-05": a_slice("draft")})
    ready.act("n = re.search(r'slice (\\S+),', prompt)[1]\nassert n == '001-01' or 'code.py' in os.listdir()\n"
              "build(); write(f'{n}.py', 'x'); commit()")
    out = ready.run("run", "--all")
    assert ends(out) == {**{f"001-0{n}": f"merged. tries: 1, $0.35. https://github.example/pull/{n}" for n in (1, 2, 3)},
                         "001-04": "not started. waits for 001-05"}
    assert all(re.match(r"\d\d:\d\d:\d\d ", x) for x in out.splitlines())
    assert not ready.claims and len(ready.lines()) == 3
    assert "nothing to start" in ready.run("run", "--all")


def test_all_with_the_owner(ready):
    ready.plan({"001-02": a_slice(needs="001-01"), "001-03": a_slice()})
    out = ends(ready.run("run", "--all"))
    assert out["001-01"].startswith("waiting for the owner") and out["001-03"].startswith("waiting for the owner")
    assert out["001-02"] == "not started. waits for 001-01"


def test_run_alone_takes_one(ready):
    ready.plan({"001-02": a_slice()})
    ready.run()
    assert len(ready.lines()) == 1


def test_run_alone_goes_on_before_it_starts_another_and_waits_for_nobody(ready):
    ready.plan({"001-02": a_slice()})
    ready.servo("if given.get('review') == 1: code = 2; answer.update(verdict='unknown', why='not now')")
    ready.run()  # 001-01 has to wait, so it goes on to 001-02
    assert len(ready.lines()) == 2 and ready.events("ready")[0]["slice"] == "001-02"
    ready.plan({"001-03": a_slice()})
    ready.servo("")
    ready.run()
    assert len(ready.lines()) == 2 and [e["slice"] for e in ready.events("ready")] == ["001-02", "001-01"]


def test_all_names_what_the_days_limit_kept_back(ready):
    ready.setting(max_usd_per_day=2.5)
    ready.plan({"001-02": a_slice(), "001-03": a_slice(title="Another"), "001-04": a_slice(needs="001-02")})
    ready.act("build(); cost = 0.6")
    why = "the day's limit: $0.70 of $2.50 is used, and the next run may cost $2.00"
    for _ in range(2):
        out = ready.run("run", "--all")
        assert ends(out) == {"001-01": "waiting for the owner. tries: 1, $0.70. https://github.example/pull/1", "001-02": f"not started. {why}",
                             "001-03": f"not started. {why}", "001-04": "not started. waits for 001-02"}
    assert [(e["slice"], e["reason"]) for e in ready.events("ended")] == [(None, why)] * 2
    assert json.loads(ready.run("status", "--json"))["unreadable_lines"] == 0


def test_it_names_a_slice_that_was_begun_and_kept_back(ready):
    ready.setting(max_usd_per_day=2.0)
    ready.act("build(); cost = 1.5")
    assert ends(ready.run("run", "--all"))["001-01"].endswith("the next run may cost $1.00")


@pytest.mark.parametrize("trouble,reason", [("gh-broken", "gh auth login"), ("setup", "`setup`"), ("limit", "`max_usd_per_day` has to be at least"),
                                            ("servo", "servo"), ("signal", "hopper was stopped")])
def test_a_run_that_ends_early_says_why_and_logs_it(ready, trouble, reason):
    ready.plan({"001-02": a_slice()})
    if trouble == "gh-broken":
        (ready.bin / "gh-broken").touch()
    elif trouble == "servo":
        ready.servo("answer = 'broken'")
    elif trouble == "signal":
        ready.act("os.kill(os.getppid(), 15); time.sleep(60)")
    else:
        ready.setting(**{"setup": {"setup": "echo no such package; exit 1"}, "limit": {"max_usd_per_day": 1.0}}[trouble])
    out = ready.run("run", "--all", code=143 if trouble == "signal" else 2)
    event, = ready.events("ended")
    assert event["slice"] is None and reason in event["reason"]
    assert reason in ends(out)["001-02"] and ends(out)["001-02"].startswith("not started")
    if trouble != "signal":
        assert reason in ends(out)["001-01"] and not ready.lines() and not ready.claims


def test_a_review_cap_that_never_fits_is_told_at_once(ready):
    ready.setting(max_usd_per_day=2.0)
    ready.plan({"servo.json": {**SERVO, "review": {**REVIEW, "max_usd": 1.5}}})
    assert "`max_usd_per_day` has to be at least" in ready.run(code=2)
    assert not ready.lines() and not ready.claims


def test_a_run_that_ends_as_it_should_logs_no_end(ready):
    ready.run("run", "--all")
    assert not ready.events("ended")


# 2. One that is stuck or stopped.
@pytest.mark.parametrize("act,state", [
    (FAILS + "build()", "stuck"),
    ("if 'slice 001-01' in prompt: write('docs/decisions/adr-0007-x.md', 'x'); commit()\nelse: build()", "stopped at a decision")])
def test_one_that_does_not_come_through_does_not_end_the_run(ready, act, state):
    ready.setting(merge="auto")
    ready.plan({"001-02": a_slice(needs="001-01"), "001-03": a_slice()})
    ready.act(act)
    out = ends(ready.run("run", "--all"))
    assert out["001-01"].startswith(state) and out["001-02"] == "not started. waits for 001-01" and out["001-03"].startswith("merged")


# 3. hopper is killed.
@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize("n", range(3, 17))
def test_killed_as_it_talks_to_github(ready, n, when):
    ready.setting(merge="auto")
    (ready.bin / "kill-at").write_text(f"{n} {when}")
    first = ready.start("run")
    first.communicate(timeout=60)
    assert first.returncode == (-signal.SIGKILL if n < 16 else 0)  # 16 is one more than it needs
    (ready.bin / "kill-at").unlink()
    ready.run()
    assert git("show", "main:code.py", cwd=ready.bare) == "x = 1"
    assert len(ready.github["pulls"]) == 1 and len(ready.lines()) == 1
    row, = json.loads(ready.run("status", "--json"))["slices"]
    assert (row["state"], row["tries"], row["cost_usd"]) == ("merged", 1, 0.35)


@pytest.mark.parametrize("hook,cost", [("if '--title' in given", 0.35), ("if 'review' in given", 1.35)])
def test_killed_as_servo_runs(ready, hook, cost):
    ready.servo(f"import os\n{hook} and not (here / 'once').exists(): (here / 'once').touch(); os.kill(os.getppid(), 9); sys.exit(1)")
    ready.start("run").communicate(timeout=60)
    ready.run()
    row, = json.loads(ready.run("status", "--json"))["slices"]
    assert (row["state"], row["tries"], row["cost_usd"]) == ("waiting for the owner", 1, cost)
    assert len(ready.github["pulls"]) == 1


def test_a_review_that_is_left_over_keeps_its_slice(ready):
    ready.plan({"001-02": a_slice()})
    ready.servo("""
import time
if given.get("review") == 1:
    with (here / "pids").open("a") as f: f.write("x")
    while not (here / "go").exists(): time.sleep(0.05)
""")
    first = ready.start("run")
    while not (ready.bin / "pids").exists():
        time.sleep(0.05)
        assert first.poll() is None, first.communicate()
    first.kill()
    first.wait()
    out = ready.run()
    assert ends(out)["001-01"].startswith("being built or reviewed") and ends(out)["001-02"].startswith("waiting for the owner")
    assert "001-01: being built or reviewed" in ready.run("status")
    assert (ready.bin / "pids").read_text() == "x"
    (ready.bin / "go").touch()
    first.communicate(timeout=60)
    time.sleep(0.5)
    ready.run()
    assert [e["slice"] for e in ready.events("ready")] == ["001-02", "001-01"]


def test_neither_a_worker_nor_setup_holds_the_lock(ready):
    look = ready.tmp / "look.py"
    look.write_text("""import json, os, sys
held = []
for n in range(256):
    try: held.append(os.fstat(n).st_ino)
    except OSError: pass
open(sys.argv[1], "a").write(json.dumps(held) + "\\n")
""")
    ready.setting(setup=f"{sys.executable} {look} {ready.tmp}/held")
    ready.act(f"subprocess.run([sys.executable, {str(look)!r}, '{ready.tmp}/held'], close_fds=False, check=True); build()")
    ready.run()
    held = [json.loads(x) for x in (ready.tmp / "held").read_text().splitlines()]
    lock = (ready.log_path.parent / "001-01.lock").stat().st_ino
    assert len(held) == 2 and all(x and lock not in x for x in held)


def test_a_worker_that_is_left_over_is_stopped_and_counts(ready):
    beat = ready.tmp / "beat"
    ready.act(f'''
if not (here / "once").exists():
    (here / "once").touch()
    subprocess.Popen(["/bin/sh", "-c", "while true; do echo x >> {beat}; sleep 0.1; done"], start_new_session=True)
    os.kill(os.getppid(), 9)
    time.sleep(60)
build()
''')
    ready.start("run").communicate(timeout=60)
    left = ready.lines()[0]["cwd"]
    assert Path(left).exists()
    ready.run()
    size = beat.stat().st_size
    time.sleep(0.5)
    assert beat.stat().st_size == size and not Path(left).parent.exists()
    assert "hopper was stopped" in ready.lines()[1]["prompt"]
    row, = json.loads(ready.run("status", "--json"))["slices"]
    assert (row["tries"], row["cost_usd"], row["cost_known"]) == (2, 2.35, False)


def test_killed_twice_is_stuck(ready):
    ready.act("os.kill(os.getppid(), 9); sys.exit()")
    for _ in range(2):
        ready.start("run").communicate(timeout=60)
    assert "001-01: stuck" in ready.run()
    assert len(ready.lines()) == 2


@pytest.mark.parametrize("pushed", [True, False])
def test_killed_at_the_claim(ready, pushed):
    ready.log_path.parent.mkdir()
    ready.log_path.write_text(json.dumps({"time": "2026-12-01T10:00:00+00:00", "slice": "001-01", "what": "claim", "try": None, "cost": None,
                                          "reason": None, "base": ready.tip()}) + "\n")
    if pushed:
        git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    ready.run()
    assert len(ready.lines()) == 1 and ready.events("ready")
    assert len(ready.events("claim")) == 2 - pushed


def test_what_could_not_be_pushed_is_not_built_again(ready):
    away = ready.tmp / "away"
    ready.servo(f"if '--title' in given: pathlib.Path({str(ready.bare)!r}).rename({str(away)!r})")
    ready.run(code=2)
    away.rename(ready.bare)
    head = ready.events("taken")[0]["head"]
    git("gc", "-q", "--prune=now", cwd=ready.work / ".git/hopper/repo.git")
    ready.servo("")
    ready.run()
    assert ready.tip("hopper/001-01") == head and len(ready.lines()) == 1 and ready.events("ready")


def test_a_surprise_with_one_slice_does_not_end_the_others(ready):
    ready.plan({"001-02": a_slice()})
    ready.gh("if method == 'PATCH' or method == 'POST' and data['calls'][-1][1].endswith('pulls') and '001-01' in sent['title']: refuse('odd')")
    out = ends(ready.run("run", "--all"))
    assert out["001-01"].startswith("not finished") and "odd" in out["001-01"] and out["001-02"].startswith("waiting for the owner")
    assert len(ready.lines()) == 2


def test_what_is_wrong_for_all_ends_the_run(ready):
    ready.plan({"001-02": a_slice()})
    ready.gh("if parts == ['pulls']: (here / 'gh-broken').touch(); refuse('login expired')")
    assert "gh auth login" in ready.run("run", "--all", code=2)
    assert len(ready.lines()) == 1


def test_a_branch_that_moved_as_it_was_merged_is_not_deleted(ready):
    ready.setting(merge="auto")
    with (ready.bin / "gh").open("a") as f:
        f.write("\nif merge: git('update-ref', 'refs/heads/' + pull['head'], 'main')\n")
    ready.run()
    assert ready.claims and ready.events("merged")


# 4. Two on one computer.
def test_another_hopper_here_leaves_it_alone(ready):
    ready.plan({"001-02": a_slice()})
    ready.act("""
if "slice 001-01" in prompt and not (here / "once").exists():
    (here / "once").touch()
    while not (here / "go").exists(): time.sleep(0.05)
    sys.exit()
build()""")
    first = ready.start("run")
    while not (ready.bin / "once").exists():
        time.sleep(0.05)
        assert first.poll() is None, first.communicate()
    status = ready.run("status")
    assert "001-01: being built" in status
    out = ready.run()
    assert ends(out)["001-01"].startswith("being built") and ends(out)["001-02"].startswith("waiting for the owner")
    first.kill()
    first.communicate()
    (ready.bin / "go").touch()
    ready.run()
    assert ends(ready.run())["001-01"].startswith("waiting for the owner")


# 5. Claims of others.
def test_a_claim_of_another_computer_is_never_touched(ready):
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    for args in (["run"], ["run", "--all"], ["status"]):
        assert "001-01: claimed by another computer" in ready.run(*args)
    assert ready.claims == ["hopper/001-01"] and not ready.lines() and not ready.log and not ready.github["pulls"]


def test_a_branch_that_is_left_over_from_another_computer_is_no_news(ready):
    ready.plan({"001-01": a_slice("done")})
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    assert "001-01" not in ready.run("status") and json.loads(ready.run("status", "--json"))["slices"] == []


def test_a_branch_that_somebody_changed_is_left_alone(ready):
    ready.gh("if 'check-runs' in path: answer['check_runs'] = []")
    ready.run()
    ready.plan({"x": "x"})
    git("update-ref", "refs/heads/hopper/001-01", "main", cwd=ready.bare)
    ready.gh("")
    assert "changed by somebody" in ready.run()
    assert not reviews(ready) and len(ready.lines()) == 1


def reviews(world):
    return [c for c in world.lines("servo-calls.jsonl") if "review" in c]


def test_a_deleted_branch_has_it_tried_again(ready):
    ready.act("write('servo.json', '{}'); build()")
    ready.run()
    git("update-ref", "-d", "refs/heads/hopper/001-01", cwd=ready.bare)
    ready.act("build()")
    ready.run()
    row, = json.loads(ready.run("status", "--json"))["slices"]
    assert (row["state"], row["tries"], row["cost_usd"]) == ("waiting for the owner", 1, 0.85)
    assert "refused" not in ready.lines()[-1]["prompt"]


# 6 and 7. The status.
@pytest.fixture
def busy(ready):
    ready.plan({"001-02": a_slice(), "001-03": a_slice(needs="001-01"), "001-04": a_slice(), "001-05": a_slice(title="The next one")})
    ready.act(FAILS + "build()")
    git("update-ref", "refs/heads/hopper/001-04", "main", cwd=ready.bare)
    ready.run()
    ready.run()
    return ready


def test_the_status(busy):
    def everything():
        return (busy.log_path.read_bytes(), git("for-each-ref", cwd=busy.bare), git("for-each-ref", cwd=busy.work),
                git("status", "--porcelain", cwd=busy.work), busy.github, busy.lines(), busy.lines("servo-calls.jsonl"))
    before = everything()
    out = busy.run("status", HOPPER_GH="/no/gh", HOPPER_SERVO="/no/servo", HOPPER_JIG="/no/jig")
    assert everything() == before
    assert out.splitlines() == [
        "001-01: stuck. tries: 2, $0.50. changes servo.json, which no worker may",
        "  next: to have it tried again, delete the branch hopper/001-01",
        "001-02: waiting for the owner. tries: 1, $0.35. https://github.example/pull/1. GitHub doesn't say how the other checks are",
        "  next: look at the checks on GitHub; to have it tried again, delete the branch hopper/001-02",
        "001-03: not started. waits for 001-01",
        "001-04: claimed by another computer",
        "  next: hopper leaves it alone; to have it tried again, delete the branch hopper/001-04",
        "the plugin jig, version 3 or later, is not installed in Claude Code, and $HOPPER_JIG names no folder with it",
        "the command /no/servo is not found, so put `servo` in your PATH, or name it in $HOPPER_SERVO",
        "the command /no/gh is not found, so put `gh` in your PATH, or name it in $HOPPER_GH",
        "next slice: 001-05, The next one",
        "used today: $0.85 of $10.00"]


def test_the_status_as_data(busy):
    git("update-ref", "refs/heads/main", git("commit-tree", "-p", "main", "-m", "x", "hopper/001-02^{tree}", cwd=busy.bare), cwd=busy.bare)
    git("update-ref", "-d", "refs/heads/hopper/001-02", cwd=busy.bare)  # as the owner merges it
    data = json.loads(busy.run("status", "--json"))
    rows = {row["slice"]: row for row in data.pop("slices")}
    assert data == {"next": "001-05", "used_today_usd": 0.85, "max_usd_per_day": 10.0, "unreadable_lines": 0, "missing": []}
    assert rows["001-02"] == {"slice": "001-02", "state": "merged", "tries": 1, "cost_usd": 0.35, "cost_known": True,
                              "pr": "https://github.example/pull/1", "reason": None, "next": None}
    assert rows["001-01"]["state"] == "stuck" and rows["001-01"]["reason"] and rows["001-01"]["pr"] is None
    assert rows["001-04"]["state"].startswith("claimed") and rows["001-04"]["tries"] == 0
    assert rows["001-03"]["reason"] == "waits for 001-01"


def test_the_status_of_what_others_did(ready):
    ready.run()
    data = ready.github
    for change, state in (({"state": "closed"}, "closed"), ({"state": "closed", "merged": True}, "merged"), ({"state": "open", "merged": False}, "waiting")):
        data["pulls"][0].update(change)
        (ready.bin / "github.json").write_text(json.dumps(data))
        row, = json.loads(ready.run("status", "--json"))["slices"]
        assert row["state"].startswith(state) and ("merge it" in (row["next"] or "")) is (state == "waiting")
    commit = git("commit-tree", "-p", "hopper/001-01", "-m", "mine", "hopper/001-01^{tree}", cwd=ready.bare)
    git("update-ref", "refs/heads/hopper/001-01", commit, cwd=ready.bare)
    out = ready.run("status")
    assert "001-01: changed by somebody. tries: 1, $0.35. https://github.example/pull/1" in out and "another computer" not in out


def test_a_plan_that_was_taken_back(ready):
    ready.act("os.kill(os.getppid(), 9); sys.exit()")
    ready.start("run").communicate(timeout=60)
    ready.plan({"001-01": a_slice("draft")})
    ready.run()
    assert len(ready.lines()) == 1
    status = ready.run("status")
    assert "goes on when it is `ready` on main again" in status and "the next `hopper run` goes on" not in status


# 8. The exit codes. The others are in the tests of what happens there.
def test_not_set_up(ready):
    ready.plan({"hopper.json": None})
    assert "not set up" in ready.run("status", code=2) and "not set up" in ready.run("run", "--all", code=2)


# 9. It stays small.
def test_the_size():
    lines = [x for path in (ROOT / "hopper").rglob("*.py") for x in path.read_text().splitlines() if x.strip()]
    assert len(lines) <= 1650


# Slice 005-02: the branch of a merged slice goes.
def merged_by_a_person(world):
    world.run()
    git("update-ref", "refs/heads/main", "hopper/001-01", cwd=world.bare)  # as GitHub would, with a commit on top of main
    data = world.github
    data["pulls"][0].update(state="closed", merged=True)
    (world.bin / "github.json").write_text(json.dumps(data))


def test_the_branch_of_a_merged_slice_goes_once(ready):
    merged_by_a_person(ready)
    ready.run("status")
    assert ready.claims == ["hopper/001-01"]
    assert "001-01: merged, and its branch hopper/001-01 is deleted" in ready.run()
    assert not ready.claims and "hopper/001-01" not in ready.run()
    assert len(ready.events("merged")) == 1


def test_a_refused_deletion_is_said_and_tried_again(ready):
    merged_by_a_person(ready)
    git("config", "receive.denyDeletes", "true", cwd=ready.bare)
    assert "001-01: merged, and its branch hopper/001-01 stays: " in ready.run()
    git("config", "receive.denyDeletes", "false", cwd=ready.bare)
    ready.run()
    assert not ready.claims and len(ready.events("merged")) == 1


# What GitHub answers when asked for closed pull requests, with the commit of each. SHA is set by the test.
CLOSED = """
if parts == ['pulls'] and method == 'GET' and 'state=closed' in path:
    answer = [{'number': p['number'], 'head': {'sha': SHA or git('rev-parse', p['head'])}} for p in data['pulls'] if p['state'] == 'closed']
"""


def killed_before_the_number_was_logged(world):
    world.gh("if method == 'POST' and parts == ['pulls']: kill[:] = [str(len(data['calls'])), 'after']")
    world.start("run").communicate(timeout=60)
    assert world.claims == ["hopper/001-01"] and world.github["pulls"] and not world.events("pr")
    git("update-ref", "refs/heads/main", "hopper/001-01", cwd=world.bare)
    data = world.github
    data["pulls"][0].update(state="closed", merged=True)
    (world.bin / "github.json").write_text(json.dumps(data))


def test_the_branch_goes_if_the_log_has_no_pull_number(ready):
    killed_before_the_number_was_logged(ready)
    ready.gh("SHA = None" + CLOSED)
    assert "001-01: merged, and its branch hopper/001-01 is deleted" in ready.run()
    ready.run()
    assert not ready.claims and len(ready.events("merged")) == 1


def test_a_merged_pull_request_of_another_commit_does_not_count(ready):
    killed_before_the_number_was_logged(ready)
    ready.gh("SHA = '0' * 40" + CLOSED)
    ready.run()
    assert ready.claims == ["hopper/001-01"] and not ready.events("merged")
