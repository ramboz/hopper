"""Slice 007-03: `status` says why a worker didn't start."""

import json

LOGIN = "print('Not logged in', file=sys.stderr); subtype = None; code = 1"
WHY = "the worker did not start: Not logged in"
SETUP = "`setup` in hopper.json failed: no such package"


def row(world):
    return json.loads(world.run("status", "--json"))["slices"][0]


def test_a_claimed_slice_has_the_reason_until_a_worker_starts(ready):
    ready.act(LOGIN)
    ready.run(code=2)
    assert ready.run("status").splitlines()[:2] == [f"001-01: not finished. {WHY}", "  next: the next `hopper run` goes on"]
    assert row(ready)["reason"] == WHY and row(ready)["tries"] == 0 and row(ready)["cost_usd"] == 0
    ready.act("build()")
    ready.run()
    assert row(ready)["reason"] is None


def test_a_failure_before_the_claim_is_said_once_by_run_and_kept_for_status(ready):
    ready.setting(setup="echo no such package >&2; exit 1")
    for _ in range(2):
        assert ready.run(code=2).count("001-01: not started") == 1
    assert f"001-01: not started. {SETUP}" in ready.run("status").splitlines() and row(ready)["reason"] == SETUP


def test_the_second_worker_is_not_told_of_a_failed_start(ready):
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


def test_the_days_limit_is_not_kept_as_a_reason(ready):
    ready.setting(max_usd_per_day=2.0)
    ready.act("subtype = 'error'; cost = 1.0")
    ready.run()
    assert "the worker ended with an error" in row(ready)["reason"] and "limit" not in row(ready)["reason"]


def test_a_slice_that_is_a_draft_again_has_no_old_reason(ready):
    """The remark of servo's review on 007-03: the reason of a failed start stayed until the slice was claimed."""
    ready.setting(setup="echo no such package >&2; exit 1")
    ready.run(code=2)
    text = (ready.seed / ready.path("001-01")).read_text()
    ready.plan({"001-01": text.replace("status: ready", "status: draft")})
    assert "001-01" not in ready.run("status") and json.loads(ready.run("status", "--json"))["slices"] == []
    assert "001-01" not in ready.run()
    ready.plan({"001-01": text})  # ready once more, and nobody has tried since
    assert row(ready)["reason"] == SETUP
