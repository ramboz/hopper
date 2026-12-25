"""Acceptance tests for slice 005-01, one per criterion."""

import json


def test_ac1_equal_shares(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    assert tally.ok("share", "1", "ana", "bo") == ["ana 5.00 EUR", "bo 5.00 EUR"]


def test_ac2_json(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05", "--currency", "USD")
    data = json.loads(tally("share", "1", "ana", "bo", "--json").stdout)
    assert [share["name"] for share in data["shares"]] == ["ana", "bo"]
    assert data["currency"] == "USD"


def test_ac3_unknown_id(tally):
    assert tally("share", "1", "ana").returncode == 1


def test_ac4_names(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    assert tally("share", "1").returncode == 2
