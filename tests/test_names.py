"""servo's check under its old and its new name (009-01), in cases that the acceptance tests leave out."""

import pytest

NEW = "servo-tests-and-rules"


def shows(name, how):
    return f"if 'check-runs' in path: answer['check_runs'][0].update(name={name!r}, conclusion={how!r})\n"


def test_servos_check_is_found_behind_100_others(ready):
    ready.gh("""
if 'check-runs' in path:
    mine = answer['check_runs']
    answer['check_runs'] = [{**mine[0], 'id': 1000 + n, 'name': f'test {n}'} for n in range(100)] if '&page=1' in path else mine
""")
    assert "001-01: waiting for the owner" in ready.run()


def test_a_check_with_another_name_is_not_servos(ready):
    ready.gh(shows("servo-tests", "success"))
    assert "the job `servo` hasn't ended, or there is none" in ready.run()


@pytest.mark.parametrize("how, words", [("skipped", "ended as `skipped`, which is no verdict"), ("cancelled", "ended as `cancelled`, which is no verdict: GitHub is asked")])
def test_the_new_name_is_in_what_it_says(ready, how, words):
    ready.gh(shows(NEW, how))
    out = ready.run()
    assert f"the job `{NEW}` {words}" in out and "job `servo`" not in out


def test_a_worker_reads_the_new_name(ready):
    ready.gh(shows(NEW, "failure"))
    ready.run()
    assert f"the check `{NEW}` has failed, and its reasons can't be read" in str(ready.lines())
