"""Slice 007-06: no "merge it", and no merge, while another check on GitHub has failed or still runs."""

import json

import pytest
from stand_ins import a_slice

FAILS = "answer.append(check('conventional-commit', 'FAILURE', 'PR Title'))"
RUNS = "answer.append(check('test (3.9)', 'IN_PROGRESS'))"
SILENT = "GitHub doesn't say how the other checks are"
AGAIN = "; to have it tried again, delete the branch hopper/001-01"


def row(world):
    return json.loads(world.run("status", "--json"))["slices"][0]


def merges(world):
    return [c for c in world.github["calls"] if c[1].endswith("/merge")]


def one_try(world):
    """No other worker, no second review, and no failed try."""
    assert len(world.lines()) == 1 and not world.events("failed") and row(world)["tries"] == 1 and row(world)["cost_usd"] == 0.35


@pytest.fixture
def auto(ready):
    ready.setting(merge="auto")
    return ready


# 2., 3. and 4. The owner merges, and a check has failed.
@pytest.mark.parametrize("code,names", [
    (FAILS, "`conventional-commit`"), ("answer.append(check('lint', 'CANCELLED'))", "`lint`"),
    ("answer.append(status('ci/scan', 'ERROR'))", "`ci/scan`"),
    ("answer.append(check('deploy', 'ACTION_REQUIRED'))", "`deploy`"), ("answer.append(check('new', 'A_NEW_WORD'))", "`new`"),
    ("answer += [check('b', 'FAILURE'), check('c', 'QUEUED'), check('a', 'TIMED_OUT'), check('b', 'FAILURE', 'Nightly')]", "`a`, `b`")])
def test_a_failed_check_is_named(ready, code, names):
    ready.others(code)
    out = ready.run()
    said = f"001-01: waiting for the owner. tries: 1, $0.35. https://github.example/pull/1. a check has failed: {names}"
    assert said in out and "merge it" not in out
    assert ready.run("status").splitlines()[:2] == [said, f"  next: look at that check{AGAIN}"]
    assert row(ready)["reason"] == f"a check has failed: {names}" and row(ready)["next"] == f"look at that check{AGAIN}"
    one_try(ready)


def test_the_status_is_that_of_now(ready):
    """The owner corrects the title, say, or a check is started again. No run of hopper is needed."""
    ready.run()
    assert row(ready)["next"] == f"merge it{AGAIN}" and row(ready)["reason"] is None
    ready.others(FAILS)
    assert "a check has failed" in row(ready)["reason"] and "merge it" not in ready.run("status")
    ready.others("")
    assert row(ready)["next"] == f"merge it{AGAIN}" and row(ready)["reason"] is None


# 4. The owner merges, and a check still runs.
def test_a_check_that_ends_soon_is_waited_for(ready):
    ready.others(f"if asked < 4: {RUNS}")
    out = ready.run()
    assert "001-01: waiting for the owner" in out and "hasn't ended" not in out and row(ready)["next"] == f"merge it{AGAIN}"


def test_a_check_that_does_not_end_is_named(ready):
    ready.others(RUNS)
    out = ready.run()
    assert "https://github.example/pull/1. a check hasn't ended: `test (3.9)`" in out and "merge it" not in out
    assert len(ready.lines("others.jsonl")) <= 7  # five, and for what it says at the end
    assert (row(ready)["state"], row(ready)["next"]) == ("waiting for the owner", f"wait for that check{AGAIN}")
    one_try(ready)


# 5. and 6. GitHub merges, and a check has failed.
@pytest.mark.parametrize("state", ["clean", "unstable", "blocked"])
def test_nothing_is_merged_that_has_a_failed_check(auto, state):
    auto.others(FAILS)
    auto.gh(f"if 'mergeable_state' in answer: answer['mergeable_state'] = {state!r}")
    why = "a check has failed: `conventional-commit`"
    out = auto.run()
    assert f"001-01: not finished. tries: 1, $0.35. https://github.example/pull/1. {why}" in out
    assert not merges(auto) and not auto.events("merged") and auto.claims
    assert (row(auto)["reason"], row(auto)["next"]) == (why, "look at that check: the next `hopper run` goes on once it has passed")
    one_try(auto)
    auto.gh("")
    auto.others("")
    assert row(auto)["reason"] is None and row(auto)["next"] == "the next `hopper run` goes on"
    assert "001-01: merged" in auto.run() and len(merges(auto)) == 1 and len(auto.lines()) == 1
    assert row(auto)["cost_usd"] == 0.35


def test_the_other_slices_go_on(auto):
    auto.plan({"001-02": a_slice()})
    auto.others("if number == 1: " + FAILS)
    out = auto.run("run", "--all")
    assert "001-01: not finished" in out and "001-02: merged" in out


# 5. GitHub merges, and a check still runs.
def test_a_check_that_ends_is_waited_for_and_then_it_is_merged(auto):
    auto.others(f"if asked < 3: {RUNS}")
    assert "001-01: merged" in auto.run()


def test_nothing_is_merged_while_a_check_runs(auto):
    auto.others(RUNS)
    assert "a check hasn't ended: `test (3.9)`" in auto.run() and not merges(auto)
    assert (row(auto)["state"], row(auto)["next"]) == ("not finished", "the next `hopper run` goes on")
    assert row(auto)["reason"] == "a check hasn't ended: `test (3.9)`"
    before = len(auto.lines("others.jsonl"))
    auto.run()
    assert len(auto.lines("others.jsonl")) == before + 2 and not merges(auto)  # once, and for what it says at the end
    one_try(auto)
    auto.others("")
    assert "001-01: merged" in auto.run() and len(auto.lines()) == 1


@pytest.mark.parametrize("late", [FAILS, RUNS])
def test_a_check_that_comes_late_is_seen(auto, late):
    """GitHub may list a job only when the one before it has ended."""
    auto.others(f"if asked > 1: {late}")
    assert "001-01: not finished" in auto.run() and not merges(auto)


# 2. Not known is not green.
@pytest.mark.parametrize("code", ["refuse('HTTP 502')", "refuse('unknown flag: --json')", "print('what?'); sys.exit()", "answer = None", "answer = []", "answer.append({'__typename': 'Other', 'context': 'x', 'state': 'SUCCESS'})",
                                  "answer.append({'__typename': 'CheckRun'})"])
def test_without_an_answer_it_says_so(ready, code):
    ready.others(code)
    out = ready.run()
    assert f"https://github.example/pull/1. {SILENT}" in out and "merge it" not in out
    assert (row(ready)["reason"], row(ready)["next"]) == (SILENT, f"look at the checks on GitHub{AGAIN}")
    ready.setting(merge="auto")
    ready.plan({"001-02": a_slice()})
    assert f"001-02: not finished. tries: 1, $0.35. https://github.example/pull/2. {SILENT}" in ready.run() and not merges(ready)
    ready.others("")
    assert "001-02: merged" in ready.run() and row(ready)["next"] == f"merge it{AGAIN}"


def test_github_may_be_back_in_a_moment(auto):
    auto.others("if asked < 3: refuse('HTTP 502')")
    assert "001-01: merged" in auto.run()


# 1. Which one counts. gauge's slice 026-05 has the same rules.
OLD, NEW = "check('test', %r, minute=1)", "check('test', %r, minute=2)"


@pytest.mark.parametrize("answer,reason", [
    (f"[{NEW % 'SUCCESS'}, {OLD % 'FAILURE'}]", None), (f"[{OLD % 'FAILURE'}, {NEW % 'SUCCESS'}]", None),
    (f"[{NEW % 'FAILURE'}, {OLD % 'SUCCESS'}]", "a check has failed: `test`"), (f"[{NEW % 'IN_PROGRESS'}, {OLD % 'SUCCESS'}]", "a check hasn't ended: `test`"),
    ("[check('test', 'FAILURE', 'CI', 1), check('test', 'SUCCESS', 'Nightly', 2)]", "a check has failed: `test`"),
    ("[{**check('test', 'FAILURE'), 'workflowName': None}, status('test')]", "a check has failed: `test`"),
    ("[status('scan', 'PENDING')]", "a check hasn't ended: `scan`"), ("[status('scan', 'EXPECTED')]", "a check hasn't ended: `scan`"),
    *((f"[{{**check('test', 'QUEUED'), 'startedAt': {none!r}}}, {OLD % how}]", "a check hasn't ended: `test`")
      for none in (None, "", "0001-01-01T00:00:00Z") for how in ("SUCCESS", "FAILURE")),
    ("[check('a', 'SKIPPED'), check('b', 'NEUTRAL')]", None), ("[check(str(n)) for n in range(170)] + [check('last', 'FAILURE')]", "a check has failed: `last`")])
def test_the_newest_of_each_name_and_workflow_counts(ready, answer, reason):
    ready.run()
    ready.others(f"answer += {answer}")
    assert row(ready)["reason"] == reason and row(ready)["next"].startswith("merge it") is (reason is None)


# 2., 4. and 7. What stays.
def test_behind_and_failed_are_both_said(ready):
    ready.run()
    ready.others(FAILS)
    ready.gh("if 'mergeable_state' in answer: answer['mergeable_state'] = 'behind'")
    assert "a check has failed: `conventional-commit`" in row(ready)["reason"] and "it is behind main" in row(ready)["reason"]
    assert row(ready)["next"] == f"the next `hopper run` brings it up to date, and has it checked and reviewed again{AGAIN}"


def test_what_was_not_reviewed_says_so_as_well(auto):
    auto.servo("if 'review' in given: answer.update(round=0, why='passed by an owner')")
    auto.others(FAILS)
    assert "001-01: waiting for the owner" in auto.run()
    assert row(auto)["reason"] == "passed by an owner; a check has failed: `conventional-commit`"
    auto.others("")
    assert row(auto)["reason"] == "passed by an owner" and row(auto)["next"] == f"merge it{AGAIN}"


def test_with_all_green_it_is_as_before(auto):
    assert "001-01: merged" in auto.run() and len(merges(auto)) == 1
    before = len(auto.lines("others.jsonl"))
    auto.run("status")
    assert len(auto.lines("others.jsonl")) == before  # nothing to ask of a slice that is merged


@pytest.mark.parametrize("state", ["stuck", "stopped at a decision"])
def test_a_slice_that_is_stuck_or_stopped_is_as_before(ready, state):
    if state == "stuck":
        ready.servo("if 'review' in given: code = 1; answer.update(verdict='fail', blockers=['code.py:1 wrong'])")
    else:
        ready.act("write('docs/decisions/adr-0007-x.md', 'x'); commit()")
    ready.others(FAILS)
    ready.run()
    assert row(ready)["state"] == state and row(ready)["pr"] and "a check has failed" not in ready.run("status")
    assert not ready.lines("others.jsonl")
