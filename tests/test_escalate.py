"""Slice 006-01: two more tries with a stronger model."""

import json

import pytest
from conftest import HOPPER, MODEL, REVIEW, ROOT, SERVO, a_slice, git
from test_finish import CALLS, TWO

from hopper.log import Stop
from hopper.project import settings

STRONG = "claude-opus-5-6"
ESCALATE = {"model": STRONG, "max_usd": 3}
NEVER = "if 'check-runs' in path: answer['check_runs'][0].update(conclusion='failure', id=40 + len((here / 'calls.jsonl').read_text().splitlines()))\n" \
        "if 'jobs' in parts: answer = f'1Z FAILED    reason of {int(parts[2]) - 40}.\\n'"


def given(call, name):
    return call["argv"][call["argv"].index(name) + 1]


@pytest.fixture
def two(ready):
    """A second model in hopper.json, and as many reviews as tries."""
    ready.setting(escalate=ESCALATE)
    ready.plan({"servo.json": {**SERVO, "review": {**REVIEW, "rounds": 4}}})
    ready.act(TWO)
    return ready


# 1. The setting.
@pytest.mark.parametrize("escalate,words", [
    ("claude-opus-5-6", "`escalate` has to be an object with `model` and `max_usd`"), ([], "`escalate` has to be an object"),
    (False, "`escalate` has to be an object"), ({}, "`escalate.model` has to be a full model name"),
    ({"model": STRONG}, "`escalate.max_usd` has to be a number of dollars above 0"), ({**ESCALATE, "max_usd": 0}, "`escalate.max_usd` has to be"),
    ({**ESCALATE, "max_usd": "3"}, "`escalate.max_usd` has to be"), ({**ESCALATE, "model": "opus"}, "`escalate.model` has to be a full model name"),
    ({**ESCALATE, "minutes": 5}, "`escalate.minutes` is not a setting")])
def test_what_is_wrong_with_it_is_said_by_name(escalate, words):
    top = {"model": MODEL, "max_usd": 1, "max_usd_per_day": 10}
    with pytest.raises(Stop) as e:
        settings(json.dumps({**top, "escalate": escalate}))
    assert words in str(e.value) and "`model` has" not in str(e.value)
    assert settings(json.dumps({**top, "escalate": ESCALATE}))["escalate"] == ESCALATE


# 2 and 6. Which model a try gets, and what it may cost.
def test_tries_three_and_four_use_the_stronger_model(two):
    two.gh(NEVER)
    out = two.run()
    assert [(given(c, "--model"), given(c, "--max-budget-usd")) for c in two.lines()] == [(MODEL, "2.00")] * 2 + [(STRONG, "3.00")] * 2
    starts = two.events("start")
    assert [(e["model"], e["cap"], e["try"]) for e in starts] == [(MODEL, 2.0, 1), (MODEL, 2.0, 2), (STRONG, 3, 3), (STRONG, 3, 4)]
    for number, model in enumerate([MODEL, MODEL, STRONG, STRONG], 1):
        assert f"001-01: try {number} starts, with {model}" in out
    bodies = [sent["body"] for method, path, sent in two.github["calls"] if sent and "title" in sent]
    assert [f"try {n} with {model}, $0.25." in body for n, (model, body) in enumerate(zip([MODEL, MODEL, STRONG, STRONG], bodies), 1)] == [True] * 4


def test_the_stronger_cap_is_kept_free_and_counts(two):
    two.act(CALLS + "if calls > 2: cost = None\nwrite('servo.json', str(calls)); commit()")
    two.setting(escalate=ESCALATE, max_usd_per_day=3.49)
    assert "$0.50 of $3.49 is used, and the next run may cost $3.00" in two.run()
    assert len(two.lines()) == 2 and not two.events("stuck")
    two.setting(escalate=ESCALATE, max_usd_per_day=6.5)
    two.run()
    assert len(two.lines()) == 4 and json.loads(two.run("status", "--json"))["used_today_usd"] == 6.5


# 3. There is no fifth.
def test_after_the_fourth_the_owner_is_asked(two):
    two.gh(NEVER)
    assert "001-01: stuck. tries: 4" in two.run()
    pull, = two.github["pulls"]
    comment, = pull["comments"]
    assert pull["labels"] == ["stuck"] and "reason of 4." in comment
    assert f"4 tries have failed: 2 with {MODEL}, 2 with {STRONG}" in comment
    two.run()
    assert len(two.lines()) == 4 and len(two.github["pulls"][0]["comments"]) == 1


def test_without_it_there_is_no_third(ready):
    ready.act(TWO)
    ready.gh(NEVER)
    assert "001-01: stuck. tries: 2" in ready.run()
    assert f"2 tries have failed: 2 with {MODEL}" in ready.github["pulls"][0]["comments"][0] and len(ready.lines()) == 2


def test_the_third_may_be_the_good_one(two):
    two.gh(NEVER.replace("if 'check-runs' in path:", "if 'check-runs' in path and len((here / 'calls.jsonl').read_text().splitlines()) < 3:"))
    assert "001-01: waiting for the owner. tries: 3" in two.run()
    assert len(two.lines()) == 3 and len(two.github["pulls"]) == 1


# 4. The prompt.
def test_the_third_hears_of_all_that_failed(two):
    two.gh(NEVER)
    two.run()
    first, second, third, fourth = (c["prompt"] for c in two.lines())
    assert "refused" not in first and "reason of 1." in second and "another way" not in second
    assert third.index("Try 2:\nFAILED    reason of 2.") < third.index("Try 1:\nFAILED    reason of 1.")
    assert fourth.index("Try 3:") < fourth.index("Try 2:") < fourth.index("Try 1:")
    for prompt in (third, fourth):
        assert "others have failed" in prompt.lower() and "drop their approach" in prompt and "another way" in prompt and "is on this branch" in prompt
    head = git("rev-parse", "hopper/001-01~2", cwd=two.bare)
    assert f"hopper/001-01={head}" in two.lines()[2]["git"]["branch --format=%(refname:short)=%(objectname)"]


def test_the_third_starts_from_main_if_nothing_was_pushed(two):
    two.act(CALLS + "if calls < 3: write('servo.json', '{}')\nbuild()")
    two.run()
    calls = two.lines()
    assert calls[0]["git"] == calls[2]["git"] and "gone" in calls[2]["prompt"] and "Try 1:\nchanges servo.json" in calls[2]["prompt"]
    assert two.events("ready")


def test_the_third_prompt_is_not_endless(two):
    two.act(CALLS + """
if calls < 3:
    for n in range(2500): write(f"tools/.claude/a-long-name-for-a-file/{calls}-{n}.md", "x")
build()""")
    two.run()
    third = two.lines()[2]["prompt"]
    assert len(third) < 8000 and "(and more)" in third and "/2-0.md" in third


# 5. What can't work starts nothing.
@pytest.mark.parametrize("more,review,words", [
    ({"escalate": {**ESCALATE, "max_usd": 11}}, {"rounds": 4}, "`max_usd_per_day` has to be at least `max_usd`, also that of `escalate`"),
    ({"escalate": ESCALATE}, {}, "`rounds` of the review in servo.json has to be at least 4"),
    ({"escalate": ESCALATE}, {"rounds": 3}, "`rounds` of the review in servo.json has to be at least 4"),
    ({}, {"rounds": 1}, "`rounds` of the review in servo.json has to be at least 2")])
def test_limits_that_do_not_fit_are_told_at_once(ready, more, review, words):
    ready.plan({"hopper.json": {**HOPPER, **more}, "servo.json": {**SERVO, "review": {**REVIEW, **review}}})
    assert words in ready.run(code=2)
    assert not ready.lines() and not ready.claims


def test_without_a_review_no_rounds_are_needed(world):
    world.setting(escalate=ESCALATE)
    world.plan({"001-01": a_slice()})
    world.run()
    assert world.events("ready")


# 7. What main says when the try starts.
def later(world, **more):
    """Code for a stand-in: main gets this hopper.json."""
    world.setting(**more)
    git("update-ref", "refs/heads/later", "main", cwd=world.bare)
    git("update-ref", "refs/heads/main", "main^", cwd=world.bare)
    return f"subprocess.run(['git', '--git-dir={world.bare}', 'update-ref', 'refs/heads/main', 'later'], check=True)\n"


def test_it_is_read_when_the_try_starts(ready):
    ready.plan({"servo.json": {**SERVO, "review": {**REVIEW, "rounds": 4}}})
    change = later(ready, escalate=ESCALATE)
    ready.gh(NEVER)
    ready.act(TWO + f"if calls == 2: {change}")
    ready.run()
    assert [given(c, "--model") for c in ready.lines()] == [MODEL] * 2 + [STRONG] * 2


def test_limits_that_came_since_are_looked_at_too(ready):
    change = later(ready, escalate=ESCALATE)  # and `rounds` is 2 still
    ready.gh(NEVER)
    ready.act(TWO + f"if calls == 2: {change}")
    assert "`rounds` of the review" in ready.run(code=2)
    assert len(ready.lines()) == 2 and not ready.events("stuck")


def test_and_before_the_first_try_of_a_later_slice(ready):
    ready.plan({"001-02": a_slice()})
    change = later(ready, escalate=ESCALATE)
    ready.act(f"build(); {change}")
    out = ready.run("run", "--all", code=2)
    assert "`rounds` of the review" in out and len(ready.lines()) == 1 and ready.claims == ["hopper/001-01"]


@pytest.mark.parametrize("stuck", [False, True])
def test_one_that_waits_gets_the_other_two_and_a_stuck_one_does_not(ready, stuck):
    ready.act(TWO)
    ready.gh(NEVER + ("" if stuck else "\nif parts[-1:] == ['labels']: refuse('HTTP 502')"))
    ready.run()
    assert len(ready.lines()) == 2 and bool(ready.events("stuck")) is stuck
    ready.setting(escalate=ESCALATE)
    ready.plan({"servo.json": {**SERVO, "review": {**REVIEW, "rounds": 4}}})
    ready.gh("")
    out = ready.run()
    assert len(ready.lines()) == (2 if stuck else 3) and ("001-01: stuck" in out) is stuck


@pytest.mark.parametrize("n", [1, 2])
def test_a_branch_that_somebody_pushed_to_after_a_try_is_left_alone(ready, n):
    ready.act(TWO)
    ready.gh(NEVER + f"\nif 'jobs' in parts and int(parts[2]) == 40 + {n}: "
             "git('update-ref', 'refs/heads/hopper/001-01', git('commit-tree', '-p', 'hopper/001-01', '-m', 'mine', 'main^{tree}'))")
    assert "001-01: changed by somebody" in ready.run()
    assert len(ready.lines()) == n and not ready.events("stuck") and git("log", "-1", "--format=%s", "hopper/001-01", cwd=ready.bare) == "mine"


# 8. hopper is killed.
@pytest.mark.parametrize("n", [3, 4])
def test_killed_in_a_later_try(two, n):
    two.gh(NEVER)
    two.act(TWO + f"\nif calls == {n}: os.kill(os.getppid(), 9); sys.exit()")
    two.start("run").communicate(timeout=60)
    assert len(two.lines()) == n and not two.events("stuck")
    out = two.run()
    assert "001-01: stuck. tries: 4" in out and [given(c, "--model") for c in two.lines()] == [MODEL] * 2 + [STRONG] * 2
    assert [e["cap"] for e in two.events("start")] == [2.0, 2.0, 3, 3]
    if n == 3:
        assert "Try 3:\nhopper was stopped" in two.lines()[3]["prompt"]


# 9. This project's own settings. test_setup.py has those of the skill.
def test_the_settings_of_this_project():
    from hopper.project import check_limit, review_rules
    wanted = settings((ROOT / "hopper.json").read_text())
    check_limit(wanted, *review_rules((ROOT / "servo.json").read_text())[:2])
    assert (wanted["max_usd"], wanted["escalate"]) == (1.5, ESCALATE)
