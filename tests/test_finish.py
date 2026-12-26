"""Slice 004-03: the check, the review and the second try."""

import json

import pytest
from conftest import HOPPER, REVIEW, SERVO, a_slice, git

import hopper.run

# The second worker changes what the first one built. `calls` counts the workers so far.
TWO = '''
calls = len((here / "calls.jsonl").read_text().splitlines())
if pathlib.Path("code.py").exists():
    write("code.py", f"x = {calls}\\n"); commit("better")
else:
    build()
'''
CALLS = 'calls = len((here / "calls.jsonl").read_text().splitlines()) if (here / "calls.jsonl").exists() else 0\n'
ONE_FAILS = CALLS + '''
if "check-runs" in path and calls == 1:
    answer["check_runs"][0].update(conclusion="failure", id=41)
if "jobs/41/logs" in path:
    answer = (here / "job.log").read_text()
'''
TIME = "2026-12-01T10:00:00.1234567Z "
REFUSED = f"""\ufeff{TIME}##[group]Run exec python3
{TIME}servo-review: waits for `servo review`, which an owner runs
{TIME}FAILED    acceptance/test_a.py fails
{TIME}  | @/etc/hosts said no
{TIME}ok        lint
{TIME}  | not this
{TIME}NOT KNOWN whether tests/test_b.py fails without the change
{TIME}servo: failed
"""
REVIEW_FAILS = CALLS + '''
if "review" in given and calls == %d:
    code = 1
    answer.update(verdict="fail", why="fail in round 1 of 2", blockers=["code.py:1 leaves out the total, for x = 0. Ask @bob"])
'''


def reviews(world):
    return [c for c in world.lines("servo-calls.jsonl") if "review" in c]


# 1. The job of the commit that was pushed, then the review.
def test_it_waits_for_the_job_of_its_commit(ready):
    ready.gh('''
if "check-runs" in path:
    asked = sum("check-runs" in c[1] for c in data["calls"])
    if asked < 3:
        answer["check_runs"] = [{**answer["check_runs"][0], "conclusion": None}] * (asked - 1)
        assert not (here / "reviewed").exists()
''')
    ready.servo("if 'review' in given: (here / 'reviewed').touch()")
    ready.run()
    asked = [c[1] for c in ready.github["calls"] if "check-runs" in c[1]]
    assert len(asked) == 3 and all(f"/commits/{ready.tip('hopper/001-01')}/" in path for path in asked)
    assert [c["review"] for c in reviews(ready)] == [1] and len(ready.lines()) == 1
    assert [(e["cost"], e["try"]) for e in ready.events("end")] == [(0.25, 1), (0.1, 1)]


@pytest.mark.parametrize("runs,passes", [
    ([(1, "failure", "github-actions"), (2, "success", "github-actions")], True),
    ([(2, "success", "github-actions"), (3, "failure", "github-actions"), (9, "success", "someone")], False)])
def test_the_last_job_of_github_itself_counts(ready, runs, passes):
    runs = [{"id": i, "conclusion": how, "app": {"slug": who}} for i, how, who in runs]
    ready.gh(f"if 'check-runs' in path: answer['check_runs'] = {runs}")
    ready.run()
    assert bool(ready.events("checked")) is passes is not bool(ready.events("failed"))


def test_a_hitch_in_the_network_is_no_failure(ready):
    ready.gh('''
if "check-runs" in path and sum("check-runs" in c[1] for c in data["calls"]) == 1:
    refuse("connection reset")
''')
    ready.run()
    assert ready.events("ready")


def test_the_review_has_to_fit_in_the_day(ready):
    ready.setting(max_usd_per_day=2.0)
    ready.act("build(); cost = 1.01")  # 2 * 0.50 is kept for the review, as servo may ask twice
    assert "the day's limit" in ready.run()
    assert not reviews(ready) and not ready.events("failed") and ready.github["pulls"][0]["draft"]
    ready.setting(max_usd_per_day=2.01)
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1


# 2. The second worker.
def test_a_failed_check_gives_its_reasons_to_a_second_worker(ready):
    ready.act(TWO)
    ready.gh(ONE_FAILS)
    (ready.bin / "job.log").write_text(REFUSED)
    ready.run()
    first, second = ready.lines()
    assert "refused" not in first["prompt"]
    reasons = "FAILED    acceptance/test_a.py fails\n  | (at)/etc/hosts said no\nNOT KNOWN whether tests/test_b.py fails without the change\n"
    assert f"The reasons:\n{reasons}" in second["prompt"]
    assert "@" not in second["prompt"].replace("@CLAUDE.md\n", "", 1)
    pull, = ready.github["pulls"]
    assert "try 2" in pull["body"] and not pull["draft"]
    assert git("log", "--format=%s", "main..hopper/001-01", cwd=ready.bare).split() == ["better", "work"]
    assert f"hopper/001-01={git('rev-parse', 'hopper/001-01^', cwd=ready.bare)}" in second["git"]["branch --format=%(refname:short)=%(objectname)"]


def test_at_most_40_lines_of_reasons(ready):
    ready.act(TWO)
    ready.gh(ONE_FAILS)
    (ready.bin / "job.log").write_text("".join(f"{TIME}FAILED    reason {n}.\n" for n in range(60)))
    ready.run()
    prompt = ready.lines()[1]["prompt"]
    assert "reason 39." in prompt and "reason 40." not in prompt


@pytest.mark.parametrize("log", ["refuse('Not Found (HTTP 404)')", "answer = 'nothing of servo'"])
def test_reasons_that_cannot_be_read_are_told_as_such(ready, log):
    ready.act(TWO)
    ready.gh(ONE_FAILS.replace('answer = (here / "job.log").read_text()', log))
    ready.run()
    assert "can't be read" in ready.lines()[1]["prompt"] and ready.events("ready")


def test_a_failed_review_gives_its_blockers_to_a_second_worker(ready):
    ready.act(TWO)
    ready.servo(REVIEW_FAILS % 1)
    ready.run()
    assert "code.py:1 leaves out the total, for x = 0. Ask (at)bob" in ready.lines()[1]["prompt"]
    assert len(reviews(ready)) == 2 and len(ready.github["pulls"]) == 1 and ready.events("ready")


def test_a_pull_request_that_the_owner_closed_is_not_replaced(ready):
    ready.act(TWO + '''
if calls == 2:
    data = json.loads((here / "github.json").read_text())
    data["pulls"][0]["state"] = "closed"
    (here / "github.json").write_text(json.dumps(data))
''')
    ready.gh(ONE_FAILS)
    (ready.bin / "job.log").write_text(REFUSED)
    assert "closed" in ready.run()
    ready.run()
    assert len(ready.github["pulls"]) == 1 and len(ready.lines()) == 2


# 3. Nothing was pushed yet.
def test_a_try_that_failed_here_is_followed_by_one_from_main(ready):
    ready.act(CALLS + "if calls == 1: write('servo.json', '{}')\nbuild()")
    ready.run()
    first, second = ready.lines()
    assert "changes servo.json" in second["prompt"] and "gone" in second["prompt"]
    assert first["git"] == second["git"] and first["cwd"] != second["cwd"]
    assert "servo.json" not in git("diff", "--name-only", "main", "hopper/001-01", cwd=ready.bare)
    assert "try 2" in ready.github["pulls"][0]["body"]


def test_a_push_that_github_refuses_is_a_failed_try(ready):
    hook = ready.bare / "hooks/pre-receive"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\nread old new ref\ngit cat-file -e "$new:bad" 2>/dev/null && exit 1\nexit 0\n')
    hook.chmod(0o755)
    ready.act(CALLS + "if calls == 1: write('bad', 'x')\nbuild()")
    ready.run()
    first, second = ready.lines()
    assert first["git"] == second["git"] and "refused the push" in second["prompt"]
    assert len(ready.github["pulls"]) == 1 and ready.events("ready")


# 4. There is no third.
def test_after_the_second_failure_the_owner_is_asked(ready):
    ready.act(TWO)
    blocker = "code.py:1 wrong. /Users/bob/x and /private/tmp/hopabc/clone/y, see @bob ```"
    ready.servo(f"if 'review' in given: code = 1; answer.update(verdict='fail', blockers=[{blocker!r}])")
    out = ready.run()
    pull, = ready.github["pulls"]
    assert pull["labels"] == ["stuck"] and pull["state"] == "open" and len(ready.lines()) == 2
    comment, = pull["comments"]
    assert "code.py:1 wrong." in comment
    for word in ("/Users", "/private", "@", "see (at)bob ```"):
        assert word not in comment
    assert "001-01: stuck" in out
    ready.run()
    assert len(ready.lines()) == 2 and len(reviews(ready)) == 2 and len(ready.github["pulls"][0]["comments"]) == 1


def test_without_a_pull_request_the_status_has_the_reasons(ready):
    ready.act("write('servo.json', '{}'); write('hopper.json', '{}'); build()")
    ready.run()
    assert len(ready.lines()) == 2 and not ready.github["pulls"]
    out = ready.run("status")
    assert "stuck" in out and "changes servo.json" in out and "changes hopper.json" in out


# 5. The owner merges.
def test_both_green_leaves_it_to_the_owner(ready):
    out = ready.run()
    pull, = ready.github["pulls"]
    assert not pull["draft"] and pull["state"] == "open" and "waiting for the owner" in out
    before = ready.tip()
    ready.run()
    assert len(ready.lines()) == 1 and len(reviews(ready)) == 1 and ready.tip() == before and ready.claims


# 6. GitHub merges.
def merges(world):
    return [c for c in world.github["calls"] if c[1].endswith("/merge")]


def test_auto_merges_what_was_checked(ready):
    ready.setting(merge="auto")
    ready.servo("(here / 'was').write_text(answer.get('commit', ''))")
    out = ready.run()
    (method, _, sent), = merges(ready)
    assert (method, sent) == ("PUT", {"sha": (ready.bin / "was").read_text(), "merge_method": "squash"})
    assert git("show", "main:code.py", cwd=ready.bare) == "x = 1"
    assert not ready.claims and "001-01: merged" in out and ready.events("merged")
    assert "001-01" not in ready.run("status")


@pytest.mark.parametrize("change", ["if merge: refuse('Pull Request is not mergeable (HTTP 405)')",
                                    "if 'mergeable_state' in answer: answer['mergeable_state'] = 'blocked'",
                                    "if method == 'READY': refuse('no')"])
def test_a_refused_merge_stays_open_and_goes_on_later(ready, change):
    ready.setting(merge="auto")
    ready.gh(change)
    out = ready.run()
    reason = ready.events("waits")[0]["reason"]
    assert "GitHub refuses" in reason and reason in out
    assert ready.claims and ready.github["pulls"][0]["state"] == "open" and "001-01: not finished" in out
    assert not merges(ready) or "blocked" not in change  # an admin's login could merge it all the same
    ready.gh("")
    ready.run()
    assert ready.events("merged") and len(ready.lines()) == 1 and len(reviews(ready)) == 1


def test_github_may_need_a_moment_to_see_the_status(ready):
    ready.setting(merge="auto")
    ready.gh("if 'mergeable_state' in answer and sum(c[1].endswith('/pulls/1') for c in data['calls']) < 3: answer['mergeable_state'] = 'blocked'")
    ready.run()
    assert ready.events("merged")


def test_a_branch_that_github_has_deleted_itself_is_no_trouble(ready):
    ready.setting(merge="auto")
    ready.gh("if merge: git('config', 'receive.denyDeletes', 'true'); gone = pull['head']")
    with (ready.bin / "gh").open("a") as f:
        f.write("\nif merge: git('update-ref', '-d', 'refs/heads/' + pull['head'])\n")
    ready.run()
    assert not ready.claims and ready.events("merged")


def test_auto_merges_nothing_that_was_not_reviewed(ready):
    ready.setting(merge="auto")
    ready.servo("if 'review' in given: answer.update(round=0, why='not reviewed: servo.json on main has no `review`')")
    out = ready.run()
    assert "waiting for the owner" in out and "not reviewed" in ready.run("status")
    assert not merges(ready) and ready.claims and not ready.github["pulls"][0]["draft"]


def test_who_may_not_review_hears_it_before_anything_is_spent(ready):
    ready.plan({"servo.json": {**SERVO, "review": REVIEW, "owners": ["alice"]}})
    assert "bob is not one of the `owners`" in ready.run(code=2)
    assert not ready.lines() and not ready.claims


# 7. `merge` as main says at that moment.
@pytest.mark.parametrize("before,after,merged", [("owner", "auto", True), ("auto", "owner", False)])
def test_merge_is_read_when_it_is_needed(ready, before, after, merged):
    ready.setting(merge=before)
    (ready.seed / "hopper.json").write_text(json.dumps({**HOPPER, "merge": after}))
    git("commit", "-qam", "later", cwd=ready.seed)
    ready.servo(f"if 'review' in given: subprocess.run(['git', 'push', '-q', 'origin', 'main'], cwd={str(ready.seed)!r}, check=True)")
    ready.run()
    assert bool(ready.events("merged")) is merged is not bool(ready.claims)


# 8. No job, or one that doesn't end.
def test_half_an_hour():
    assert hopper.run.PAUSE * hopper.run.POLLS == 1800


@pytest.mark.parametrize("runs", ["[]", "[{**answer['check_runs'][0], 'conclusion': None}]", "[{**answer['check_runs'][0], 'conclusion': 'cancelled'}]"])
def test_a_job_that_does_not_end_is_neither_pass_nor_failure(ready, runs):
    ready.gh(f"if 'check-runs' in path: answer['check_runs'] = {runs}")
    out = ready.run()
    assert "30 minutes" in out and "001-01: not finished" in out
    assert not ready.events("failed", "checked") and not reviews(ready) and ready.github["pulls"][0]["draft"]
    ready.gh("")
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1 and len(ready.github["pulls"]) == 1


# 9. No verdict.
@pytest.mark.parametrize("change", [
    "code = 2; answer.update(verdict='unknown', why='no Claude login')", "answer.update(verdict='fail')", "code = 1", "code = 2",
    "answer = 'no Claude login'", "answer['commit'] = 'f' * 40", "del answer['blockers']", "code = 1; answer.update(verdict='fail', commit='f' * 40)"])
def test_no_verdict_is_no_failed_try(ready, change):
    ready.servo(f"if 'review' in given: {change}")
    out = ready.run()
    assert "the review" in ready.events("waits")[0]["reason"] and "001-01: not finished" in out
    if "login" in change and "why" in change:
        assert "no Claude login" in out
    assert not ready.events("failed", "reviewed") and len(ready.lines()) == 1 and ready.github["pulls"][0]["draft"]
    ready.servo("")
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1


@pytest.mark.parametrize("cost", ["answer['cost_usd'] = None", "answer = 'x'", "answer['cost_usd'] = -1"])
def test_a_review_that_does_not_tell_its_cost_counts_as_its_cap(ready, cost):
    ready.servo(f"if 'review' in given: {cost}")
    ready.run()
    assert json.loads(ready.run("status", "--json"))["used_today_usd"] == 1.25


def test_without_a_review_in_servo_json_the_owner_still_gets_it(world):
    world.plan({"001-01": a_slice()})
    world.servo("if 'review' in given: answer.update(why='not reviewed: servo.json on main has no `review`', cost_usd=0, round=0)")
    assert "not reviewed" in world.run()
    assert world.events("ready")
