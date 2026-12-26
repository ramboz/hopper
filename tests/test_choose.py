"""Slice 004-01: the next slice, and what it may cost."""

import json
import os
import threading
import time
from datetime import datetime, timedelta

import pytest
from conftest import HOPPER, SERVO, a_slice, git

from hopper.log import Log, NotStarted, Stop
from hopper.project import Project


def stamp(**back):
    return (datetime.now().astimezone() - timedelta(**back)).isoformat(timespec="seconds")


def line(what, slice_id="009-01", number=1, cost=None, time=None, **more):
    return json.dumps({"time": time or stamp(), "slice": slice_id, "what": what, "try": number, "cost": cost, "reason": None, **more}) + "\n"


def spent(cost, run="a", **more):
    return line("start", run=run, cap=2.0, until=0, **more) + line("end", run=run, cost=cost, **more)


def write_log(world, text):
    world.log_path.parent.mkdir(exist_ok=True)
    world.log_path.write_text(text)


# 1. From main as it is on the remote now.
def test_main_on_the_remote_counts_and_nothing_else(world):
    world.plan({"001-01": a_slice()})  # after the owner's checkout was made
    git("checkout", "-q", "-b", "other", cwd=world.work)
    for name, text in {"hopper.json": "{}", world.path("000-01"): a_slice()}.items():
        path = world.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git("add", "hopper.json", cwd=world.work)

    def state():
        return [git(*a.split(), cwd=world.work) for a in ("status --porcelain", "for-each-ref", "symbolic-ref HEAD", "stash list")]
    before = state()
    world.run()
    assert world.claims == ["hopper/001-01"]
    assert state() == before
    assert not (world.work / ".git/FETCH_HEAD").exists()


@pytest.mark.parametrize("name", ["trunk", "master"])
def test_the_main_branch_may_have_another_name(world, name):
    world.plan({"001-01": a_slice()})
    git("branch", "-m", "main", name, cwd=world.bare)
    world.act(f"(here / 'main-was').write_text(git('rev-parse', {name!r}))\nbuild()")
    world.run()
    world.run()
    assert (world.bin / "main-was").read_text() == world.tip(name)
    assert world.github["pulls"][0]["base"] == name


def test_a_pilot_works_for_another_branch(ready):
    git("push", "-q", "origin", "main:pilot", cwd=ready.seed)
    ready.plan({"001-01": a_slice("draft"), "hopper.json": {**HOPPER, "merge": "auto"}})  # none of this is on the other one
    main, pilot = ready.tip(), ready.tip("pilot")
    ready.act("(here / 'pilot-was').write_text(git('rev-parse', 'pilot'))\nbuild()")
    ready.run(HOPPER_BRANCH="pilot")
    pull, = ready.github["pulls"]
    assert pull["base"] == "pilot" and pull["state"] == "open" and ready.events("ready")
    assert (ready.bin / "pilot-was").read_text() == pilot and ready.tip("hopper/001-01^") == pilot
    assert (ready.tip(), ready.tip("pilot")) == (main, pilot)
    assert "waiting for the owner" in ready.run("status", HOPPER_BRANCH="pilot")
    assert "nothing to start" in ready.run()  # without it, main counts


@pytest.mark.parametrize("name,why", [("nope", "nope"), ("hopper/001-01", "hopper/001-01")])
def test_a_pilot_needs_a_branch_that_is_there_and_is_no_claim(ready, name, why):
    git("branch", "hopper/001-01", "main", cwd=ready.bare)
    assert why in ready.run(code=2, HOPPER_BRANCH=name)
    assert not ready.lines() and not ready.github["pulls"]


@pytest.mark.parametrize("files,words", [
    ({"hopper.json": "[]"}, "hopper.json on pilot is not a JSON object"), ({"hopper.json": {**HOPPER, "merge": "yes"}}, "hopper.json on pilot: `merge` has to be"),
    ({"servo.json": {**SERVO, "workers": []}}, "servo.json on pilot: `workers`")])
def test_what_is_wrong_names_the_branch_that_it_is_on(ready, files, words):
    main = ready.tip()
    ready.plan(files)
    git("branch", "pilot", "main", cwd=ready.bare)
    git("update-ref", "refs/heads/main", main, cwd=ready.bare)
    assert words in ready.run(code=2, HOPPER_BRANCH="pilot")


def test_it_works_from_a_worktree_with_the_same_log(world):
    world.plan({"001-01": a_slice()})
    git("worktree", "add", "-q", str(world.tmp / "second"), cwd=world.work)
    world.run(cwd=world.tmp / "second")
    assert world.log[0]["slice"] == "001-01"


def test_settings_of_the_owners_repository_do_no_harm(world):
    world.plan({"001-01": a_slice()})
    for setting in ("core.repositoryformatversion 1", "extensions.worktreeConfig true", f"core.worktree {world.work}", "core.hooksPath .husky",
                    "remote.origin.promisor true", "remote.origin.partialclonefilter blob:none", "push.followTags true", "fetch.prune true",
                    "remote.origin.push refs/heads/*:refs/heads/*", "protocol.version 0"):
        git("config", *setting.split(" ", 1), cwd=world.work)
    git("config", "uploadpack.allowFilter", "true", cwd=world.bare)
    git("tag", "-am", "x", "v1", cwd=world.work)
    world.run()
    world.run(cwd=world.work / ".git")
    assert len(world.github["pulls"]) == 1 and not git("tag", cwd=world.bare)


# 2. Not set up, or not valid.
@pytest.mark.parametrize("name", ["hopper.json", "servo.json"])
def test_a_missing_file_is_named(world, name):
    world.plan({name: None, "001-01": a_slice()})
    assert name in world.run(code=2)
    assert not world.claims and not world.lines()


@pytest.mark.parametrize("change,key", [
    ({"modle": 1}, "modle"), ({"model": None}, "model"), ({"max_usd": None}, "max_usd"), ({"max_usd_per_day": None}, "max_usd_per_day"),
    ({"model": "sonnet"}, "model"), ({"model": "sonnet[1m]"}, "model"), ({"model": "claude-sonnet"}, "model"), ({"max_usd": 0}, "max_usd"),
    ({"max_usd": -1}, "max_usd"), ({"max_usd": "2"}, "max_usd"), ({"max_usd": True}, "max_usd"), ({"max_usd_per_day": 0}, "max_usd_per_day"),
    ({"max_usd": float("inf")}, "max_usd"), ({"max_usd": float("nan")}, "max_usd"), ({"max_usd": 0.001}, "max_usd"),
    ({"minutes": 0}, "minutes"), ({"merge": "yes"}, "merge"), ({"hosts": "a.b"}, "hosts"), ({"tools": [1]}, "tools"), ({"setup": ""}, "setup"),
])
def test_a_setting_that_is_wrong_is_named(world, change, key):
    data = {k: v for k, v in {**HOPPER, **change}.items() if v is not None}
    world.plan({"hopper.json": data, "001-01": a_slice()})
    assert f"`{key}`" in world.run(code=2)
    assert not world.claims


@pytest.mark.parametrize("text", ["{", "[]", ""])
def test_a_file_that_is_not_an_object_is_refused(world, text):
    world.plan({"hopper.json": text, "001-01": a_slice()})
    assert "hopper.json" in world.run(code=2)


def test_servo_has_to_know_the_branches_of_workers(world):
    world.plan({"servo.json": {**SERVO, "workers": ["bot/*"]}, "001-01": a_slice()})
    assert "`workers`" in world.run(code=2)


def test_no_remote_is_no_crash(world):
    world.bare.rename(world.tmp / "gone")
    assert "hopper stops: git ls-remote" in world.run(code=2)


# 3 and 4. Which one is next, and why the others are not.
def choose():
    project = Project()
    project.read()
    free, passed = project.choose()
    return [s.id for s in free], passed


def test_the_order_and_the_reasons(world, inside):
    world.plan({
        "010-01": a_slice(), "002-10": a_slice(), "002-02": a_slice(needs="[001-01, 001-03]"),
        "001-01": a_slice("done"), "001-02": a_slice("draft"), "001-03": a_slice("done 2026-01-01"),
        "003-01": a_slice(tests=None), "003-02": a_slice(needs="001-02"), "003-03": a_slice(needs="[001-01, 009-09]"),
        "003-04": a_slice(), "003-05": a_slice(needs=""), "003-06": a_slice(tests="acceptance/none.py"),
        "003-07": a_slice(needs="[]"),
        "docs/specs/README.md": "---\nstatus: ready\n---\n",
        "docs/specs/004-a/slice-01-a.md": a_slice(), "docs/specs/004-b/slice-01-b.md": a_slice()})
    git("branch", "hopper/003-04", "main", cwd=world.bare)
    free, passed = choose()
    assert free == ["002-02", "002-10", "003-07", "010-01"]
    assert passed == {
        "003-01": "no `tests:`", "003-02": "waits for 001-02", "003-03": "needs 009-09, which doesn't exist", "003-04": "claimed",
        "003-05": "needs (nothing named), which doesn't exist", "003-06": "main has no acceptance/none.py", "004-01": "two slices have this id"}


def test_run_says_why_and_ends(world):
    world.plan({"001-01": a_slice("draft"), "001-02": a_slice(needs="001-01")})
    out = world.run()
    assert "001-02: not started. waits for 001-01" in out and "001-01:" not in out and "nothing to start" in out


# 5. The claim.
def test_a_claim_only_creates(world, inside):
    project = Project()
    project.read()
    assert project.claim("001-01", project.main) is True
    assert world.tip("hopper/001-01") == world.tip()
    assert project.claim("001-01", project.main) is False
    world.plan({"x": "x"})
    git("push", "-q", "origin", "main:hopper/001-02", cwd=world.seed)
    assert project.claim("001-02", project.main) is False  # it is at another commit
    assert world.tip("hopper/001-02") == world.tip()


def test_a_claim_that_the_server_refuses_is_not_someone_elses(world, inside):
    hook = world.bare / "hooks/pre-receive"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    with pytest.raises(Stop, match="001-01"):
        Project().claim("001-01", world.tip())


def test_two_hoppers_at_once_take_two_slices(world):
    world.plan({"001-01": a_slice(), "001-02": a_slice(), "001-03": a_slice()})
    git("clone", "-q", str(world.bare), str(world.tmp / "elsewhere"), cwd=world.tmp)  # another computer
    world.act("time.sleep(0.5)\nbuild()")
    runs = [world.start("run"), world.start("run"), world.start("run", cwd=world.tmp / "elsewhere")]
    for r in runs:
        out = r.communicate(timeout=60)[0]
        assert r.returncode == 0, out
    assert world.claims == ["hopper/001-01", "hopper/001-02", "hopper/001-03"]
    assert len(world.github["pulls"]) + len(world.lines()) >= 4
    assert len({c["prompt"] for c in world.lines()}) == 3


# 6 and 7. The day's limit.
@pytest.mark.parametrize("used,starts", [(8.0, True), (8.01, False)])
def test_the_next_cap_has_to_fit(world, used, starts):
    world.plan({"001-01": a_slice()})
    write_log(world, spent(5.0) + spent(used - 5.0, run="b") + spent(9.0, run="c", time=stamp(days=1)))
    out = world.run()
    assert bool(world.lines()) == starts == bool(world.claims)
    assert starts or ("10.00" in out and "8.01" in out)


def limit(tmp_path, text):
    """What of the day's limit is used, read from what hopper says."""
    (tmp_path / "log.jsonl").write_text(text)
    with pytest.raises(NotStarted) as stop:
        Log(tmp_path).check_room(1000, 1)
    assert stop.value.code == 0
    return float(str(stop.value).split("$")[1].split()[0])


def test_no_cost_counts_as_the_cap(tmp_path):
    start = line("start", run="a", cap=2.0, until=0)
    assert limit(tmp_path, start) == 2.0  # it died, or it still runs
    assert limit(tmp_path, start + line("end", run="a")) == 2.0
    assert limit(tmp_path, start + line("end", run="a", cost=0.5)) == 0.5
    assert limit(tmp_path, start + line("end", run="b", cost=0.5)) == 2.5


def test_what_is_missing_in_the_log_counts_at_its_worst(tmp_path):
    bare = json.dumps({"time": stamp(), "slice": "009-01", "what": "start", "run": "a", "cap": 2.0, "until": 0}) + "\n"
    assert limit(tmp_path, bare) == 2.0
    assert limit(tmp_path, '{"time": "2026\n' + line("end", run="a", cost=9.9)) == 9.9
    assert limit(tmp_path, '{"time": "2026\n' + line("end", run="a", cap=2.0)) == 2.0


def test_what_started_yesterday_and_still_runs_counts(tmp_path):
    old = stamp(days=1)
    assert limit(tmp_path, line("start", run="a", cap=2.0, until=time.time() + 60, time=old)) == 2.0
    assert limit(tmp_path, line("start", run="a", cap=2.0, until=time.time() - 60, time=old)) == 0
    assert limit(tmp_path, line("start", run="a", cap=2.0, until=0, time=old) + line("end", run="a", cost=0.7)) == 0.7


def test_two_at_the_same_moment_cannot_both_use_the_last_of_it(tmp_path):
    won = []

    def start(n):
        try:
            Log(tmp_path).start(f"001-0{n}", 1, "worker", 2.0, 30, 3.0)
            won.append(n)
        except Stop as e:
            assert e.code == 0
    threads = [threading.Thread(target=start, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(won) == 1


# 8. The log.
def test_a_line_that_cannot_be_read_is_counted(world):
    world.plan({"001-01": a_slice()})
    write_log(world, 'x{\n[]\n{"time": "x"}\n' + line("end", cost="much") + line("start") + "\n" + spent(1.0) + '{"torn": ')
    assert "6 lines" in world.run()
    assert len(world.lines()) == 1
    events = Log(world.log_path.parent)
    events.check_room(8.65, 10)
    assert events.unreadable == 6


def test_what_a_line_has(world):
    world.plan({"001-01": a_slice()})
    world.run()
    for event in world.log:
        assert {"time", "slice", "what", "try", "cost", "reason"} <= set(event)
        assert datetime.fromisoformat(event["time"]).tzinfo
    assert [e["what"] for e in world.log] == ["claim", "start", "end", "taken", "pr", "checked", "start", "end", "reviewed", "ready"]
    assert git("status", "--porcelain", cwd=world.work) == ""
    assert os.path.dirname(world.log_path).endswith(".git/hopper")
