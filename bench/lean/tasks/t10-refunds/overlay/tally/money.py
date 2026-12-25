"""Amounts are whole cents."""

import re

_AMOUNT = re.compile(r"^(-?)(\d+)(?:\.(\d{1,2}))?$")


def parse(text: str) -> int:
    """'12.5' -> 1250. Raises ValueError for anything but up to two decimals."""
    match = _AMOUNT.match(text.strip())
    if not match:
        raise ValueError(f"not an amount: {text!r}")
    sign, whole, cents = match.groups()
    return int(sign + whole) * 100 + int((cents or "").ljust(2, "0"))


def show(cents: int) -> str:
    """1250 -> '12.50'."""
    return f"{cents // 100}.{cents % 100:02d}"
