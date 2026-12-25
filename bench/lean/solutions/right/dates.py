"""Dates are plain calendar days, written YYYY-MM-DD (ADR-0011)."""

import datetime
import re
from typing import Tuple


def parse_day(text: str) -> str:
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        raise ValueError(f"not a date (YYYY-MM-DD): {text!r}")
    datetime.date.fromisoformat(text)
    return text


def month_bounds(month: str) -> Tuple[str, str]:
    """'2026-01' -> ('2026-01-01', '2026-01-31')."""
    if not re.match(r"^\d{4}-\d{2}$", month):
        raise ValueError(f"not a month (YYYY-MM): {month!r}")
    first = datetime.date.fromisoformat(month + "-01")
    following = (first.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return first.isoformat(), (following - datetime.timedelta(days=1)).isoformat()


def today() -> str:
    return datetime.date.today().isoformat()
