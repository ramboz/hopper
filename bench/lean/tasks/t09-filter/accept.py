"""Acceptance tests for slice 009-01, one per criterion."""

import json


def _some(tally):
    for day, category in ((5, "Food"), (6, "Bus"), (7, "Food"), (8, "Bus")):
        tally.ok("add", "1", category, "--date", f"2026-01-0{day}")


def _ids(tally, *args):
    return [int(line.split()[0]) for line in tally.ok("list", *args)]


def test_ac1_category(tally):
    _some(tally)
    assert _ids(tally, "--category", "Food") == [1, 3]


def test_ac2_last(tally):
    _some(tally)
    assert _ids(tally, "--last", "2") == [3, 4]
    assert _ids(tally, "--last", "9") == [1, 2, 3, 4]


def test_ac3_both(tally):
    _some(tally)
    assert _ids(tally, "--category", "Food", "--last", "1") == [3]


def test_ac4_negative(tally):
    assert tally("list", "--last", "-1").returncode == 2


def test_ac5_json(tally):
    _some(tally)
    data = json.loads(tally("list", "--json", "--category", "Bus").stdout)
    assert [e["id"] for e in data["expenses"]] == [2, 4]
