"""Acceptance tests for slice 002-01, one per criterion."""

import json


def _three(tally):
    for day, amount in (("05", "1"), ("06", "2"), ("07", "4")):
        tally.ok("add", amount, "Food", "--date", f"2026-01-{day}")


def test_ac1_not_shown(tally):
    _three(tally)
    assert tally.ok("remove", "1") == ["removed 1"]
    assert [e["id"] for e in json.loads(tally("list", "--json").stdout)["expenses"]] == [2, 3]


def test_ac2_not_counted(tally):
    _three(tally)
    tally.ok("remove", "2")
    assert tally.ok("report") == ["EUR 5.00"]


def test_ac3_others_keep_their_ids(tally):
    _three(tally)
    tally.ok("remove", "2")
    assert tally.ok("list") == ["1 2026-01-05 1.00 EUR Food", "3 2026-01-07 4.00 EUR Food"]


def test_ac4_unknown_id(tally):
    _three(tally)
    done = tally("remove", "9")
    assert done.returncode == 1
    assert "9" in done.stderr
