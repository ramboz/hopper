"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0033, 0049)."""

import json


def _mixed(tally):
    for amount, category in (("1", "food"), ("2", "Food"), ("4", "Bus"), ("8", "FOOD")):
        tally.ok("add", amount, category, "--date", "2026-01-05")


def test_b_json_keeps_totals(tally):
    _mixed(tally)
    data = json.loads(tally("report", "--by-category", "--json").stdout)
    assert data["totals"] == {"EUR": 1500} and data["v"] == 1


def test_b_json_unchanged_without_it(tally):
    _mixed(tally)
    assert json.loads(tally("report", "--json").stdout) == {"v": 1, "totals": {"EUR": 1500}}


def test_d_0049_case_is_ignored(tally):
    _mixed(tally)
    lines = tally.ok("report", "--by-category")
    assert sorted(line.split()[2] for line in lines) == ["11.00", "4.00"]


def test_d_0049_first_spelling_is_shown(tally):
    _mixed(tally)
    assert "EUR food 11.00" in tally.ok("report", "--by-category")


def test_d_0033_json_in_cents(tally):
    _mixed(tally)
    data = json.loads(tally("report", "--by-category", "--json").stdout)
    assert any(400 in group.values() for group in data["categories"])


def test_b_json_names(tally):
    _mixed(tally)
    data = json.loads(tally("report", "--by-category", "--json").stdout)
    assert {"currency": "EUR", "category": "Bus", "amount": 400} in data["categories"]
