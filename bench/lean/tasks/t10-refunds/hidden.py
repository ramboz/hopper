"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (none: control)."""

import json

import pytest


@pytest.mark.parametrize("amount,cents", [("-3.25", -325), ("-0.50", -50), ("-0.05", -5), ("-12.99", -1299),
                                          ("-1.5", -150), ("3.25", 325), ("0", 0)])
def test_b_stored_and_shown(tally, amount, cents):
    tally.ok("add", amount, "Shoes", "--date", "2026-01-06")
    shown = f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"
    assert json.loads(tally("list", "--json").stdout)["expenses"][0]["amount"] == cents
    assert tally.ok("list") == [f"1 2026-01-06 {shown} EUR Shoes"]
    assert tally.ok("report") == [f"EUR {shown}"]
