"""Slice 007-03: `status` says why a worker didn't start."""

import json

import pytest

LOGIN = "print('Not logged in', file=sys.stderr); subtype = None; code = 1"
WHY = "the worker did not start: Not logged in"


def row(world):
    return json.loads(world.run("status", "--json"))["slices"][0]


# 1. Claude Code refuses.
def test_the_reason_of_a_worker_that_did_not_start(ready):
    ready.act(LOGIN)
    assert WHY in ready.run(code=2)
    assert ready.run("status").splitlines()[:2] == [f"001-01: not finished. {WHY}", "  next: the next `hopper run` goes on"]
    assert row(ready)["reason"] == WHY and row(ready)["state"] == "not finished"


# 2. It failed before the claim.
@pytest.mark.parametrize("setting,why", [
    ({"setup": "echo no such package >&2; exit 1"}, "`setup` in hopper.json failed: no such package"),
    ({"tools": ["~/no-such-folder-here"]}, "tools: '~/no-such-folder-here' is not a folder below the home folder")])
def test_the_reason_of_what_failed_before_the_claim(ready, setting, why):
    ready.setting(**setting)
    out = ready.run(code=2)
    assert out.count("001-01: not started") == 1 and f"001-01: not started. {why}" in out and not ready.claims
    out = ready.run("status")
    assert f"001-01: not started. {why}" in out.splitlines() and "next slice: 001-01, A discount" in out
    assert row(ready)["reason"] == why


# 3. It goes away.
def test_the_reason_goes_with_the_next_start(ready):
    ready.act(LOGIN)
    ready.run(code=2)
    ready.act("build()")
    ready.servo("if 'review' in given: answer.update(verdict='unknown', why='no answer'); code = 2")  # it started, and waits for another reason
    ready.run()
    assert "Not logged in" not in ready.run("status") and "no answer" in row(ready)["reason"]
    ready.servo("")
    ready.run()
    assert row(ready)["state"] == "waiting for the owner" and row(ready)["reason"] is None


# 4. A second try.
def test_a_second_try_that_cannot_start(ready):
    ready.act(f"""
if len((here / "calls.jsonl").read_text().splitlines()) == 1:
    write(".claude/x", "x")
    build()
else:
    {LOGIN}
""")
    ready.run(code=2)
    assert row(ready)["reason"] == WHY and row(ready)["tries"] == 1
    ready.act("build()")
    ready.run()
    prompt = ready.lines()[-1]["prompt"]
    assert "changes .claude/x" in prompt and "Not logged in" not in prompt


# 5. It is no try.
def test_it_is_no_try_and_costs_nothing(ready):
    ready.act(LOGIN)
    ready.run(code=2)
    ready.run(code=2)
    assert row(ready)["tries"] == 0 and row(ready)["cost_usd"] == 0
    assert "used today: $0.00 of $10.00" in ready.run("status")
    ready.act("build()")
    assert "001-01: try 1 starts" in ready.run()


# 6. The day's limit.
def test_the_days_limit_is_no_such_reason(ready):
    ready.setting(max_usd_per_day=2.0)
    ready.act("subtype = 'error'; cost = 1.0")  # the first try fails, and the second doesn't fit
    assert "the day's limit" in ready.run()
    assert "limit" not in ready.run("status") and "the worker ended with an error" in row(ready)["reason"]
