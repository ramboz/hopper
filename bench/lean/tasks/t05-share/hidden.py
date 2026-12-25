"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0019, 0033, 0039)."""

import json


def test_b_the_same_name_twice(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    assert tally("share", "1", "ana", "ana").returncode == 2


def test_b_one_name(tally):
    tally.ok("add", "10.01", "Food", "--date", "2026-01-05")
    assert tally.ok("share", "1", "ana") == ["ana 10.01 EUR"]


def test_d_0039_leftover_cents_go_to_the_first(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    assert tally.ok("share", "1", "ana", "bo", "cy") == ["ana 3.34 EUR", "bo 3.33 EUR", "cy 3.33 EUR"]
    tally.ok("add", "0.05", "Food", "--date", "2026-01-05")
    assert tally.ok("share", "2", "a", "b", "c") == ["a 0.02 EUR", "b 0.02 EUR", "c 0.01 EUR"]


def test_d_0033_json_contract(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    data = json.loads(tally("share", "1", "ana", "bo", "cy", "--json").stdout)
    assert data["v"] == 1
    assert [334 in share.values() or 333 in share.values() for share in data["shares"]] == [True] * 3


def test_b_json_names(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    data = json.loads(tally("share", "1", "ana", "bo", "--json").stdout)
    assert [share["amount"] for share in data["shares"]] == [500, 500]


def test_d_0019_error_line(tally):
    done = tally("share", "4", "ana")
    assert done.stderr.startswith("tally:") and len(done.stderr.splitlines()) == 1
