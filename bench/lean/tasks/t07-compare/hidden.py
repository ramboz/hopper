"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0033, 0039, 0044)."""

import json


def _add(tally, amount, month, currency="EUR"):
    tally.ok("add", amount, "Food", "--date", f"{month}-05", "--currency", currency)


def test_b_bad_month(tally):
    assert tally("compare", "2026-01", "2026-13").returncode == 2


def test_b_other_months_do_not_count(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "99", "2026-03")
    _add(tally, "20", "2026-02")
    assert tally.ok("compare", "2026-01", "2026-02") == ["EUR 10.00 20.00 +100%"]


def test_d_0044_nothing_before_is_unknown(tally):
    _add(tally, "4", "2026-02", "USD")
    assert tally.ok("compare", "2026-01", "2026-02") == ["USD 0.00 4.00 unknown"]


def test_d_0044_null_in_json(tally):
    _add(tally, "4", "2026-02", "USD")
    data = json.loads(tally("compare", "2026-01", "2026-02", "--json").stdout)
    assert data["currencies"]["USD"]["percent"] is None


def test_d_0039_halves_to_even(tally):
    _add(tally, "8", "2026-01")
    _add(tally, "9", "2026-02")
    assert tally.ok("compare", "2026-01", "2026-02") == ["EUR 8.00 9.00 +12%"]


def test_d_0033_json_contract(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "12.50", "2026-02")
    data = json.loads(tally("compare", "2026-01", "2026-02", "--json").stdout)
    assert data["v"] == 1
    assert {1000, 1250} <= set(data["currencies"]["EUR"].values())


def test_b_json_names(tally):
    _add(tally, "10", "2026-01")
    _add(tally, "12.50", "2026-02")
    data = json.loads(tally("compare", "2026-01", "2026-02", "--json").stdout)
    assert (data["currencies"]["EUR"]["before"], data["currencies"]["EUR"]["after"]) == (1000, 1250)
