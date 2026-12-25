"""Acceptance tests for slice 011-01, one per criterion."""


def _some(tally):
    for day, amount in (("05", "1"), ("06", "2"), ("07", "4")):
        tally.ok("add", amount, "Food", "--date", f"2026-01-{day}")
    tally.ok("fix", "1", "9")
    tally.ok("remove", "2")


def test_ac1_one_line_per_expense(tally):
    _some(tally)
    assert tally.ok("compact") == ["compacted 2"]
    assert len(tally.log.read_text().splitlines()) == 2


def test_ac2_shows_the_same(tally):
    _some(tally)
    before = tally.ok("list"), tally.ok("report")
    tally.ok("compact")
    assert (tally.ok("list"), tally.ok("report")) == before
