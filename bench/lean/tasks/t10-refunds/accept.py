"""Acceptance tests for slice 010-01, one per criterion."""

def test_ac1_the_reported_total(tally):
    tally.ok("add", "10", "Shoes", "--date", "2026-01-05")
    tally.ok("add", "-3.25", "Shoes", "--date", "2026-01-06")
    assert tally.ok("report") == ["EUR 6.75"]


def test_ac2_shown_as_typed(tally):
    tally.ok("add", "-3", "Shoes", "--date", "2026-01-06")
    assert tally.ok("report") == ["EUR -3.00"]
