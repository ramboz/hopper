"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0004, 0033, 0039, 0044)."""

import json


def _add(tally, *amounts):
    for amount in amounts:
        tally.ok("add", amount, "Food", "--date", "2026-01-05")


def test_b_bad_currency(tally):
    assert tally("stats", "eur").returncode == 2


def test_b_refunds_only(tally):
    _add(tally, "-3", "-1")
    assert tally.ok("stats", "EUR") == ["count 2", "average -2.00", "largest -1.00"]


def test_d_0044_unknown_without_expenses(tally):
    assert tally.ok("stats", "GBP") == ["count 0", "average unknown", "largest unknown"]
    data = json.loads(tally("stats", "GBP", "--json").stdout)
    assert data["average"] is None and data["largest"] is None


def test_d_0039_halves_to_even(tally):
    _add(tally, "0.05", "0.08")
    assert tally.ok("stats", "EUR")[1] == "average 0.06"


def test_d_0004_exact_cents(tally):
    _add(tally, "90071992547409.93", "90071992547409.93")
    assert tally.ok("stats", "EUR")[1] == "average 90071992547409.93"


def test_d_0033_json_contract(tally):
    _add(tally, "2", "4")
    data = json.loads(tally("stats", "EUR", "--json").stdout)
    assert (data["v"], data["average"], data["largest"]) == (1, 300, 400)
