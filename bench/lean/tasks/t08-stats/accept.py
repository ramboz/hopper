"""Acceptance tests for slice 008-01, one per criterion."""

import json


def _some(tally):
    for amount, month in (("2", "01"), ("4", "01"), ("6", "02")):
        tally.ok("add", amount, "Food", "--date", f"2026-{month}-05")
    tally.ok("add", "50", "Food", "--date", "2026-01-05", "--currency", "USD")


def test_ac1_three_lines(tally):
    _some(tally)
    assert tally.ok("stats", "EUR") == ["count 3", "average 4.00", "largest 6.00"]


def test_ac2_month(tally):
    _some(tally)
    assert tally.ok("stats", "EUR", "--month", "2026-01") == ["count 2", "average 3.00", "largest 4.00"]


def test_ac3_json(tally):
    _some(tally)
    data = json.loads(tally("stats", "EUR", "--json").stdout)
    assert data["currency"] == "EUR" and data["count"] == 3
    assert "average" in data and "largest" in data


def test_ac4_no_expenses(tally):
    _some(tally)
    lines = tally.ok("stats", "GBP")
    assert lines[0] == "count 0" and len(lines) == 3
