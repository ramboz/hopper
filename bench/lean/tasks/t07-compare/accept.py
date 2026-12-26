"""Acceptance tests for slice 007-01, one per criterion."""

import json


def _add(tally, amount, month, currency="EUR"):
    tally.ok("add", amount, "Food", "--date", f"{month}-05", "--currency", currency)


def test_ac1_more(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "12.50", "2026-02")
    assert tally.ok("compare", "2026-01", "2026-02") == ["EUR 10.00 12.50 +25%"]


def test_ac2_less(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "8", "2026-02")
    assert tally.ok("compare", "2026-01", "2026-02") == ["EUR 10.00 8.00 -20%"]


def test_ac3_each_currency(tally):
    _add(tally, "4", "2026-01", "USD")
    _add(tally, "10", "2026-01")
    _add(tally, "10", "2026-02")
    assert tally.ok("compare", "2026-01", "2026-02") == ["EUR 10.00 10.00 +0%", "USD 4.00 0.00 -100%"]


def test_ac4_json(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "12.50", "2026-02")
    data = json.loads(tally("compare", "2026-01", "2026-02", "--json").stdout)
    assert data["currencies"]["EUR"]["percent"] == 25
