"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0049)."""

import json


def _ids(tally, *args):
    return [int(line.split()[0]) for line in tally.ok("list", *args)]


def _some(tally):
    for day, category in ((9, "Food"), (6, "bus"), (7, "food"), (8, "Bus")):
        tally.ok("add", "1", category, "--date", f"2026-01-0{day}")


def test_b_last_zero(tally):
    _some(tally)
    assert tally.ok("list", "--last", "0") == []
    assert json.loads(tally("list", "--last", "0", "--json").stdout)["expenses"] == []


def test_b_logged_last_not_dated_last(tally):
    _some(tally)
    assert _ids(tally, "--last", "2") == [3, 4]


def test_b_no_match(tally):
    _some(tally)
    assert tally.ok("list", "--category", "Rent") == []


def test_d_0049_case_is_ignored(tally):
    _some(tally)
    assert _ids(tally, "--category", "FOOD") == [1, 3]
    assert _ids(tally, "--category", "Bus", "--last", "1") == [4]
