"""Slice 009-01: servo's check counts under its old and its new name."""

import json

import pytest

NEW = "servo-tests-and-rules"


def runs(*found):
    """GitHub's answer, which has only the runs of the name that was asked for, if one was."""
    found = [{"id": i, "name": name, "conclusion": how, "app": {"slug": app}} for i, name, how, app in found]
    return ("if 'check-runs' in path:\n    import re\n    name = re.search('check_name=([^&]+)', path)\n"
            f"    answer['check_runs'] = [x for x in {found!r} if not name or x['name'] == name[1]]")


def run(number, name, how="success", app="github-actions"):
    return number, name, how, app


def row(world):
    return json.loads(world.run("status", "--json"))["slices"][0]


# 1. and 5.
@pytest.mark.parametrize("name", ["servo", NEW])
def test_it_goes_on_when_it_passed(ready, name):
    ready.gh(runs(run(7, name)))
    assert "001-01: waiting for the owner" in ready.run()
    assert row(ready)["next"].startswith("merge it") and len(ready.lines()) == 1


@pytest.mark.parametrize("name", ["servo", NEW])
def test_it_is_merged(ready, name):
    ready.setting(merge="auto")
    ready.gh(runs(run(7, name)))
    ready.run()
    assert [c for c in ready.github["calls"] if c[1].endswith("/merge")]


# 2.
@pytest.mark.parametrize("name", ["servo", NEW])
def test_what_it_refused_is_read(ready, name):
    ready.gh(runs(run(41, name, "failure")) + "\nif '/jobs/41/logs' in path: answer = '2026-12-26T10:00:00.0Z FAILED    changes owner files\\n'")
    ready.run()
    assert any("/jobs/41/logs" in c[1] for c in ready.github["calls"])
    assert "changes owner files" in json.dumps(ready.lines())


# 3.
@pytest.mark.parametrize("old, new", [(7, 8), (8, 7)])
def test_the_newer_of_both_counts(ready, old, new):
    ready.gh(runs(run(old, "servo", "success" if old > new else "failure"), run(new, NEW, "success" if new > old else "failure")))
    assert "001-01: waiting for the owner" in ready.run() and len(ready.lines()) == 1


# 6.
@pytest.mark.parametrize("name", ["servo", NEW])
def test_the_messages_name_it_as_github_does(ready, name):
    ready.gh(runs(run(7, name, None)))
    assert f"the job `{name}` hasn't ended" in ready.run()


def test_without_one_it_is_called_as_before(ready):
    ready.gh(runs())
    assert "the job `servo` hasn't ended, or there is none" in ready.run()


# 4.
@pytest.mark.parametrize("name", ["servo", NEW])
def test_a_run_of_another_app_does_not_count(ready, name):
    ready.gh(runs(run(7, name, app="somebody")))
    ready.run()
    assert not any("review" in c for c in ready.lines("servo-calls.jsonl"))
