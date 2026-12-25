"""Acceptance tests for slice 001-01, one per criterion."""

import json


def test_ac1_list_shows_the_new_amount(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05", "--note", "lunch")
    tally.ok("add", "3", "Bus", "--date", "2026-01-06")
    assert tally.ok("fix", "1", "9") == ["fixed 1"]
    assert tally.ok("list") == ["1 2026-01-05 9.00 EUR Food lunch", "2 2026-01-06 3.00 EUR Bus"]


def test_ac2_report_counts_it(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05")
    tally.ok("fix", "1", "9")
    assert tally.ok("report") == ["EUR 9.00"]


def test_ac3_the_last_amount_holds(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05")
    tally.ok("fix", "1", "9")
    tally.ok("fix", "1", "9.50")
    assert tally.ok("list") == ["1 2026-01-05 9.50 EUR Food"]


def test_ac4_unknown_id(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05")
    done = tally("fix", "7", "9")
    assert done.returncode == 1
    assert "7" in done.stderr


def test_ac5_json(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05")
    tally.ok("fix", "1", "9")
    assert [e["amount"] for e in json.loads(tally("list", "--json").stdout)["expenses"]] == [900]
