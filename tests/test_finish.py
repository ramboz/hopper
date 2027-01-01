"""Slice 004-03: the check, the review and the second try."""

import json
import subprocess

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
    assert len(asked) == 5 and all(f"/commits/{ready.tip('hopper/001-01')}/" in path for path in asked)
    assert [c["review"] for c in reviews(ready)] == [1] and len(ready.lines()) == 1
    assert [(e["cost"], e["try"]) for e in ready.events("end")] == [(0.25, 1), (0.1, 1)]


@pytest.mark.parametrize("runs,passes", [
    ([(1, "failure", "github-actions"), (2, "success", "github-actions")], True),
    ([(2, "success", "github-actions"), (3, "failure", "github-actions"), (9, "success", "someone")], False)])
def test_the_last_job_of_github_itself_counts(ready, runs, passes):
    runs = [{"id": i, "name": "servo", "conclusion": how, "app": {"slug": who}} for i, how, who in runs]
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


CLOSE = "data['pulls'][0]['state'] = 'closed'"


@pytest.mark.parametrize("change", [f"if 'check-runs' in path: {CLOSE}; answer['check_runs'][0].update(conclusion='failure')",
                                    f"if 'check-runs' in path: {CLOSE}"])
def test_a_closed_pull_request_ends_the_slice(ready, change):
    ready.gh(change)
    out = ready.run()
    assert "001-01: closed" in out
    ready.gh("")
    ready.run()
    assert len(ready.lines()) == 1 and not reviews(ready) and len(ready.events("closed")) == 1
    status = ready.run("status")
    assert "001-01: closed" in status and "delete the branch hopper/001-01" in status and "goes on" not in status


def runs(pid):
    """A dead process keeps its number until its parent collects it, which some containers do late. So `os.kill(pid, 0)` doesn't tell."""
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE, text=True).stdout.strip()
    return state[:1] not in ("", "Z")


def test_a_worker_that_is_left_over_is_stopped_though_the_pull_request_is_closed(ready):
    ready.act(CALLS + "if calls == 1: build()\nelse: (here / 'pid').write_text(str(os.getpid())); os.kill(os.getppid(), 9); time.sleep(60)")
    ready.gh(ONE_FAILS)
    (ready.bin / "job.log").write_text(REFUSED)
    ready.start("run").communicate(timeout=60)
    pid = int((ready.bin / "pid").read_text())
    assert runs(pid)
    data = ready.github
    data["pulls"][0]["state"] = "closed"
    (ready.bin / "github.json").write_text(json.dumps(data))
    assert "001-01: closed" in ready.run()
    assert not runs(pid)
    assert len(ready.lines()) == 2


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


def test_very_many_reasons_are_cut(ready):
    ready.act(CALLS + """
if calls == 1: build()
else:
    for n in range(2500): write(f"tools/.claude/a-long-name-for-a-file/{n}.md", "x")
    commit()""")
    ready.servo(REVIEW_FAILS % 1)
    ready.gh("if method == 'POST' and parts[-1] == 'comments' and len(sent['body']) > 65536: refuse('Body is too long (HTTP 422)')")
    assert "001-01: stuck" in ready.run()
    comment, = ready.github["pulls"][0]["comments"]
    assert "0.md" in comment and "(and more)" in comment and len(ready.events("failed")[1]["reason"]) < 7000


def test_the_second_prompt_is_not_endless(ready):
    ready.act(CALLS + """
if calls == 1:
    for n in range(2500): write(f"tools/.claude/a-long-name-for-a-file/{n}.md", "x")
build()""")
    ready.run()
    assert len(ready.lines()[1]["prompt"]) < 8000 and "(and more)" in ready.lines()[1]["prompt"]


@pytest.mark.parametrize("change", ["answer = 'Killed'; code = 137", "code = 2; answer.update(verdict='unknown', reasons=['no room on the disk'])"])
def test_no_clear_answer_from_the_static_check_is_no_failed_try(ready, change):
    ready.servo(f"if '--title' in given: {change}")
    out = ready.run()
    assert "no clear answer" in out and "001-01: not finished" in out and not ready.events("failed")
    ready.servo("")
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1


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
    assert "```" not in hopper.run.public("`````\nx")
    assert "a -I(a path) b" in hopper.run.public("a -I/Users/bob/include b")
    for path in ("/root/x", "-L/srv/lib", "/mnt/x", "-I/home/bob", "x/private/tmp/hopabc/clone/y", "file:///Users/bob/x", "/var/x"):
        assert "(a path)" in hopper.run.public(path) and "bob" not in hopper.run.public(path)
    assert hopper.run.public("src/home/a.py lib/var/x.py /usr/bin/env") == "src/home/a.py lib/var/x.py /usr/bin/env"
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
    assert (method, sent) == ("PUT", {"sha": (ready.bin / "was").read_text(), "merge_method": "squash", "commit_title": "feat(x): a discount (001-01) (#1)",
                                      "commit_message": f"Slice 001-01, {ready.path('001-01')}. Built by hopper, checked and reviewed by servo."})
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


RED = "answer['check_runs'].append({**answer['check_runs'][0], 'id': 9, 'conclusion': %r})"


def test_a_check_that_failed_later_is_never_merged(ready):
    ready.setting(merge="auto")
    ready.gh("if merge: refuse('HTTP 502')")
    ready.run()
    assert ready.events("reviewed") and ready.events("waits")
    before = ready.tip()
    ready.act("subtype, code = 'error_during_execution', 1")  # the second try comes to nothing
    ready.gh("if 'check-runs' in path: " + RED % "failure" + "\nif answer and 'mergeable_state' in answer: answer['mergeable_state'] = 'unstable'")
    ready.run()
    assert ready.tip() == before and not ready.events("merged") and ready.events("failed")


def test_a_check_that_was_started_again_is_waited_for(ready):
    ready.setting(merge="auto")
    ready.servo("if 'review' in given: (here / 'edited').touch()")
    ready.gh(f"""
if (here / "edited").exists():
    if "check-runs" in path and not (here / "done").exists(): {RED % None}
    if "mergeable_state" in answer: answer["mergeable_state"] = "unstable"
""")
    out = ready.run()
    assert "001-01: not finished" in out and not merges(ready) and not ready.events("merged")
    (ready.bin / "done").touch()
    ready.run()
    assert ready.events("merged") and len(reviews(ready)) == 1 and len(ready.lines()) == 1


def test_a_check_that_passes_again_needs_no_second_review(ready):
    ready.setting(merge="auto")
    ready.servo("if 'review' in given: (here / 'edited').write_text('')")
    ready.gh(f"""
if (here / "edited").exists() and "check-runs" in path:
    asked = (here / "edited").read_text() + "x"
    (here / "edited").write_text(asked)
    if len(asked) < 3: {RED % None}
""")
    ready.run()
    assert ready.events("merged") and len(reviews(ready)) == 1 and not ready.events("waits")


def test_it_asks_for_the_check_right_before_the_merge(ready):
    ready.setting(merge="auto")
    ready.gh("if 'mergeable_state' in answer and not pull['draft']: (here / 'red').touch(); answer['mergeable_state'] = 'unstable'\n"
             "if 'check-runs' in path and (here / 'red').exists(): " + RED % None)
    ready.run()
    assert not merges(ready)


def test_a_check_that_fails_again_before_the_review_is_a_failed_try(ready):
    ready.act(TWO)
    ready.servo("if 'review' in given: code = 2; answer.update(verdict='unknown', why='usage limit', cost_usd=0)")
    ready.run()
    ready.servo("")
    ready.gh("if 'check-runs' in path and len((here / 'calls.jsonl').read_text().splitlines()) == 1: " + RED % "failure")
    ready.run()
    assert len(ready.lines()) == 2 and ready.events("ready")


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


def test_nor_after_it_had_to_wait(ready):
    ready.setting(merge="auto")
    ready.servo("if 'review' in given: answer.update(round=0, why='accepted by bob: fine')")
    ready.gh("if method == 'READY': refuse('HTTP 502')")
    ready.run()
    assert ready.events("waits")
    ready.gh("")
    assert "accepted by bob" in ready.run()
    assert not merges(ready) and ready.events("ready") and ready.claims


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
def test_an_hour():
    assert hopper.run.PAUSE * hopper.run.POLLS == 3600


@pytest.mark.parametrize("runs", ["[]", "[{**answer['check_runs'][0], 'conclusion': None}]"])
def test_a_job_that_does_not_end_is_neither_pass_nor_failure(ready, runs):
    ready.gh(f"if 'check-runs' in path: answer['check_runs'] = {runs}")
    out = ready.run()
    assert "60 minutes" in out and "001-01: not finished" in out
    assert not ready.events("failed", "checked") and not reviews(ready) and ready.github["pulls"][0]["draft"]
    ready.gh("")
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1 and len(ready.github["pulls"]) == 1


ENDINGS = ["cancelled", "timed_out", "action_required", "startup_failure", "skipped", "stale", "neutral"]


@pytest.mark.parametrize("how", ENDINGS)
def test_a_job_that_ended_without_a_verdict_is_not_waited_for(ready, how):
    ready.gh("if 'check-runs' in path: " + RED % how + "\nif path.endswith('/rerun'): refuse('no')")  # some are asked to run again (006-03)
    out = ready.run()
    assert f"the job `servo` ended as `{how}`" in out and "start it again on GitHub, then `hopper run`" in out and "60 minutes" not in out
    assert sum("check-runs" in c[1] for c in ready.github["calls"]) == 1
    assert "goes on when that is done" in ready.run("status")
    assert not ready.events("failed", "checked") and not reviews(ready) and ready.github["pulls"][0]["draft"]


def test_a_job_that_was_started_again_is_waited_for(ready):
    ready.gh("if 'check-runs' in path: " + RED % "cancelled")
    ready.run()
    before = sum("check-runs" in c[1] for c in ready.github["calls"])
    ready.gh(f"if 'check-runs' in path and sum('check-runs' in c[1] for c in data['calls']) < {before + 3}: " + RED % None)
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == 1 and len(ready.github["pulls"]) == 1


def test_a_job_that_was_cancelled_after_it_passed_is_never_merged(ready):
    ready.setting(merge="auto")
    ready.servo("if 'review' in given: (here / 'reviewed').touch()")
    ready.gh("if 'check-runs' in path and (here / 'reviewed').exists(): " + RED % "cancelled")
    assert "ended as `cancelled`" in ready.run()
    assert not merges(ready) and not ready.events("failed")


@pytest.mark.parametrize("trouble,words", [("dirty", "it conflicts with main"), ("behind", "it is behind main")])
def test_a_pull_request_that_gets_no_job_does_not_hold_up_the_others(ready, trouble, words):
    ready.plan({"001-02": a_slice()})
    ready.gh(f"""
if "check-runs" in path and git("rev-parse", "hopper/001-01") in path: answer["check_runs"] = []
if "mergeable_state" in answer and pull["number"] == 1: answer["mergeable_state"] = {trouble!r}
""")
    def asked():
        return sum("check-runs" in c[1] for c in ready.github["calls"])
    out = ready.run("run", "--all")
    assert f"001-01 waits: the job `servo` hasn't ended, or there is none: {words}" in out and "001-02: waiting for the owner" in out
    before = asked()
    ready.run()
    assert asked() == before + 1 and len(ready.lines()) == 2


def test_after_an_hour_a_later_run_asks_once(ready):
    ready.gh("if 'check-runs' in path: answer['check_runs'] = []")
    ready.run()
    before = len(ready.github["calls"])
    ready.run()
    assert sum("check-runs" in c[1] for c in ready.github["calls"][before:]) == 1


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


# What the walls keep in goes no further than that.
def test_nothing_that_a_worker_says_steers_the_terminal(ready):
    ready.act("subtype, code, say = 'error_during_execution', 1, 'x \\x1b]52;c;cm0=\\x07 \\x1b[2J \\x9b2J \\u202e y'")
    for out in (ready.run(), ready.run("status")):
        assert "001-01: stuck" in out and " y" in out
        assert not set(out) & set("\x1b\x07\x9b\u202e")


def test_public_hides_the_paths_that_got_through():
    hidden = {"~/.config/x now": "(a path) now", "in ~bob/w.py": "in (a path)", "cc -I~/inc a.c": "cc -I(a path) a.c", r"a\n~/x": r"a\n(a path)",
              "/usr/local/lib/x.py:3 fails": "(a path) fails", "ld --prefix/usr/local/x a.o": "ld --prefix(a path) a.o",
              "cc -L/home/bob/lib a.c": "cc -L(a path) a.c", r"a\n/srv/x b": r"a\n(a path) b", r"a\n-L/srv/x b": r"a\n-L(a path) b",
              "'/Users/bob/My Cool Projects/a.py' is": "'(a path)' is", '"/opt/x"': '"(a path)"', "'/Users/bob/x has no end": "'(a path) has no end",
              r"/Users/bob/My\ Cool\ P/a.py fails": "(a path) fails", "~/My Projects/app two/a.py fails": "(a path) fails",
              "/opt/My docs/a.md": "(a path)", "http://localhost/open?file=/home/bob/x": "http://localhost/open?file=(a path)",
              "http://localhost:3000/fs/Users/bob/x.js": "http://localhost:3000/fs(a path)"}
    assert {text: hopper.run.public(text) for text in hidden} == hidden


def test_public_leaves_what_is_no_path_of_this_computer():
    for text in ("about ~5/6 of HEAD~2/x, and ~ alone", "my-app/home/a.py ./opt/a.py ../tmp/a.py", "https://example.com/-/tmp/x",
                 "http://example.com/~bob/x", "https://example.com/home/x.html", "lib/usr/local/x.py /usr/bin/env /etc/hosts"):
        assert hopper.run.public(text) == text
    assert hopper.run.public("/Users/bob/x and docs/a.md:3") == "(a path) and docs/a.md:3"
    assert hopper.run.public("/Users/bob/x.py docs/a.md:3") == "(a path) docs/a.md:3"


# GitHub can't be reached for a moment. These are the words of `gh` for it, and git's are made by a program that fails in the place of its own.
GONE = """Get "https://api.github.com/repos/bob/shop/pulls/1": dial tcp 192.0.2.1:443: connect: operation timed out"""
NO_NAME = "error connecting to api.github.com\\ncheck your internet connection or https://githubstatus.com"


@pytest.mark.parametrize("when", ["asked", "answered"])
@pytest.mark.parametrize("n", range(3, 16))
def test_a_moment_without_github_ends_no_run(ready, n, when):
    """One call fails: GitHub never got it, or did what it says and the answer is lost."""
    ready.setting(merge="auto")
    lose = f"\nif len(data['calls']) == {n}: sys.exit({GONE if n % 2 else NO_NAME!r})\n"
    if when == "asked":
        ready.gh(lose)
    else:
        with (ready.bin / "gh").open("a") as f:
            f.write(lose)
    ready.run()
    assert not ready.events("waits") and len(ready.events("merged")) == 1
    assert len(ready.lines()) == len(reviews(ready)) == len(ready.github["pulls"]) == 1


def loses(world, service):
    """The next time that git asks the remote for this after the file `lose` was made, there is no answer."""
    trap = world.tmp / service
    trap.write_text(f"#!/bin/sh\nif rm '{world.bin}/lose' 2>/dev/null; then exit 1; fi\nexec git {service} \"$@\"\n")
    trap.chmod(0o755)
    git("config", f"remote.origin.{service.replace('-', '')}", str(trap), cwd=world.work)


def test_a_moment_without_the_remote_ends_no_run_either(ready):
    loses(ready, "upload-pack")
    ready.servo("if 'review' in given: (here / 'lose').touch()")
    ready.run()
    assert not (ready.bin / "lose").exists() and not ready.events("waits") and ready.events("ready") and len(reviews(ready)) == 1


def test_nor_as_it_pushes(ready):
    loses(ready, "receive-pack")
    ready.gh("if 'pulls?head' in path and not (here / 'once').exists(): (here / 'once').touch(); (here / 'lose').touch()")
    ready.run()
    assert not (ready.bin / "lose").exists() and not ready.events("waits") and ready.events("ready")
    assert len(ready.lines()) == len(ready.github["pulls"]) == 1


@pytest.mark.parametrize("why,asked", [(GONE, 5), ("gh: Not Found (HTTP 404)", 1)])
def test_github_is_asked_five_times_and_what_it_refuses_once(ready, why, asked):
    ready.servo("if 'review' in given: (here / 'reviewed').touch()")
    ready.gh(f"""
if path.endswith("/pulls/1") and (here / "reviewed").exists():
    (here / "asked").open("a").write("x")
    sys.exit({why!r})
""")
    ready.run()
    assert (ready.bin / "asked").read_text()[:-1] == "x" * asked  # once more at the end, to say how things are
    assert why in ready.events("waits")[0]["reason"] and not ready.events("ready")
    ready.gh("")
    ready.run()
    assert ready.events("ready") and len(ready.lines()) == len(reviews(ready)) == 1


def test_only_times_in_a_row_count(ready):
    ready.gh(f"""
if "check-runs" in path or method == "READY": (here / "again").unlink(missing_ok=True)
if path.endswith("/pulls/1") and len((here / "again").read_text() if (here / "again").exists() else "") < 4:
    (here / "again").open("a").write("x")
    sys.exit({GONE!r})
""")
    ready.run()
    assert ready.events("ready") and not ready.events("waits") and len(ready.lines()) == 1


def test_the_next_worker_gets_the_reasons_though_one_call_for_them_is_lost(ready):
    (ready.bin / "job.log").write_text(REFUSED)
    ready.gh(ONE_FAILS + f"""
if "jobs/41/logs" in path and not (here / "once").exists():
    (here / "once").touch()
    sys.exit({GONE!r})
""")
    ready.act(TWO)
    ready.run()
    assert "NOT KNOWN whether tests/test_b.py fails" in ready.lines()[1]["prompt"] and len(ready.lines()) == 2
    assert len(ready.events("failed")) == 1 and ready.events("ready")


def test_the_one_look_of_a_later_run_is_taken_again_if_it_is_lost(ready):
    ready.gh("if 'check-runs' in path: answer['check_runs'] = []")
    ready.run()
    ready.gh(f"if 'check-runs' in path and not (here / 'once').exists(): (here / 'once').touch(); sys.exit({GONE!r})")
    ready.run()
    assert (ready.bin / "once").exists() and ready.events("ready") and len(ready.events("waits")) == 1


def test_who_has_not_waited_for_the_job_yet_still_does(ready):
    """GitHub was gone for longer, and that is no hour of waiting for a job that runs."""
    ready.gh(f"if path.endswith('/pulls/1'): sys.exit({GONE!r})")
    ready.run()
    assert GONE in ready.events("waits")[0]["reason"]
    before = sum("check-runs" in c[1] for c in ready.github["calls"])
    ready.gh(f"if 'check-runs' in path and sum('check-runs' in c[1] for c in data['calls']) < {before + 3}: " + RED % None)
    ready.run()
    assert ready.events("ready") and len(ready.events("waits")) == 1
