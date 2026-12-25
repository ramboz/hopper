"""Acceptance tests for slice 004-01, one per criterion."""

import json


def _rates(tally, **rates):
    path = tally.folder / "rates.json"
    path.write_text(json.dumps(rates))
    return path


def _trip(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    tally.ok("add", "10", "Food", "--date", "2026-02-05", "--currency", "USD")


def test_ac1_one_total(tally):
    _trip(tally)
    assert tally.ok("report", "--in", "EUR", "--rates", _rates(tally, USD="0.9")) == ["EUR 19.00"]


def test_ac2_month(tally):
    _trip(tally)
    rates = _rates(tally, USD="0.9")
    assert tally.ok("report", "--month", "2026-02", "--in", "EUR", "--rates", rates) == ["EUR 9.00"]


def test_ac3_json(tally):
    _trip(tally)
    done = tally("report", "--json", "--in", "EUR", "--rates", _rates(tally, USD="0.9"))
    assert json.loads(done.stdout)["totals"] == {"EUR": 1900}


def test_ac4_both_options_or_none(tally):
    assert tally("report", "--in", "EUR").returncode == 2
    assert tally("report", "--rates", _rates(tally, USD="0.9")).returncode == 2


def test_ac5_bad_rates_file(tally):
    _trip(tally)
    assert tally("report", "--in", "EUR", "--rates", tally.folder / "none.json").returncode == 1
