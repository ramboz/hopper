"""Slice 007-06: all checks of a pull request count, not only servo's two."""

import json

FAILS = "answer.append(check('lint', 'FAILURE'))"


def row(world):
    return json.loads(world.run("status", "--json"))["slices"][0]


def merges(world):
    return [c for c in world.github["calls"] if c[1].endswith("/merge")]


def test_the_newest_run_of_a_check_counts(ready):
    ready.run()
    ready.others("answer += [check('lint', 'FAILURE', minute=1), check('lint', minute=2)]")
    assert row(ready)["reason"] is None
    ready.others("answer += [check('lint', minute=1), check('lint', 'FAILURE', minute=2), check('b', 'QUEUED')]")
    assert row(ready)["reason"] == "a check has failed: `lint`"
    assert row(ready)["next"].startswith("look at that check; ")


def test_auto_waits_with_a_failed_check_and_merges_once_it_passes(ready):
    ready.setting(merge="auto")
    ready.others(FAILS)
    ready.run()
    assert not merges(ready) and row(ready)["state"] == "not finished" and row(ready)["tries"] == 1
    assert row(ready)["next"] == "look at that check: the next `hopper run` goes on once it has passed"
    ready.others("")
    assert "001-01: merged" in ready.run() and len(merges(ready)) == 1 and len(ready.lines()) == 1


def test_auto_looks_twice(ready):
    ready.setting(merge="auto")
    ready.others("if asked > 1: answer.append(check('late', 'QUEUED'))")
    assert "a check hasn't ended: `late`" in ready.run() and not merges(ready)


def test_one_green_look_as_the_time_is_up_is_not_two(ready):
    """The stand-in's half hour is 3 looks: green only on the last of them."""
    ready.setting(merge="auto")
    ready.others("if asked != 3: answer.append(check('slow', 'QUEUED'))")
    assert "a check hasn't ended: `slow`" in ready.run() and not merges(ready)


def test_the_last_green_look_is_looked_at_once_more(ready):
    ready.setting(merge="auto")
    ready.others("if asked < 3: answer.append(check('slow', 'QUEUED'))")
    assert "001-01: merged" in ready.run() and len(merges(ready)) == 1


def test_what_github_says_of_merging_is_asked_again_after_the_checks(ready):
    """A review asks for changes during the wait, say. GitHub would let an admin merge all the same."""
    ready.setting(merge="auto")
    ready.gh("if 'mergeable_state' in answer: answer['mergeable_state'] = 'blocked' if (here / 'others.jsonl').exists() else 'unstable'")
    assert "it says `blocked`" in ready.run() and not merges(ready)
