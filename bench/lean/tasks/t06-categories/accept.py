"""Acceptance tests for slice 006-01, one per criterion."""

import json


def _some(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    tally.ok("add", "4", "Bus", "--date", "2026-01-06")
    tally.ok("add", "2.50", "Food", "--date", "2026-02-05")
    tally.ok("add", "7", "Food", "--date", "2026-02-06", "--currency", "USD")


def test_ac1_per_category(tally):
    _some(tally)
    assert tally.ok("report", "--by-category") == ["EUR Bus 4.00", "EUR Food 12.50", "USD Food 7.00"]


def test_ac2_month(tally):
    _some(tally)
    assert tally.ok("report", "--by-category", "--month", "2026-01") == ["EUR Bus 4.00", "EUR Food 10.00"]


def test_ac3_json(tally):
    _some(tally)
    data = json.loads(tally("report", "--by-category", "--json").stdout)
    assert [(c["currency"], c["category"]) for c in data["categories"]] == [
        ("EUR", "Bus"), ("EUR", "Food"), ("USD", "Food")]


def test_ac4_unchanged_without_it(tally):
    _some(tally)
    assert tally.ok("report") == ["EUR 16.50", "USD 7.00"]
