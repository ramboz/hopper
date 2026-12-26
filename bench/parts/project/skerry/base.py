"""Errors, money, time and lengths."""

import os
import re
from datetime import datetime, timedelta, timezone

OFFSET = timedelta(hours=2)  # line time against UTC, all year
STAMP = "%Y-%m-%dT%H:%MZ"
TYPED = "%Y-%m-%d %H:%M"


class SkerryError(Exception):
    """A rule refuses the command."""

    code = 1


class BadInput(SkerryError):
    code = 2


class NotFound(SkerryError):
    code = 3


def now(option=None):
    """The moment of this command, as a stamp. The only place that reads the clock."""
    text = option or os.environ.get("SKERRY_NOW")
    if text:
        return parse_time(text)
    return datetime.now(timezone.utc).strftime(STAMP)


def to_dt(stamp):
    return datetime.strptime(stamp, STAMP)


def parse_time(text):
    """Line time as typed, to a stamp."""
    try:
        return (datetime.strptime(text.strip(), TYPED) - OFFSET).strftime(STAMP)
    except ValueError:
        raise BadInput(f"not a time: {text!r} (use YYYY-MM-DD HH:MM)") from None


def show_time(stamp):
    return (to_dt(stamp) + OFFSET).strftime(TYPED)


def line_day(stamp):
    """The day of a stamp in line time, YYYY-MM-DD."""
    return show_time(stamp)[:10]


def parse_day(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise BadInput(f"not a day: {text!r} (use YYYY-MM-DD)") from None


def minutes_between(first, second):
    """Minutes from the first stamp to the second, negative if it is earlier."""
    return int((to_dt(second) - to_dt(first)).total_seconds() // 60)


def add_minutes(stamp, minutes):
    return (to_dt(stamp) + timedelta(minutes=minutes)).strftime(STAMP)


def parse_money(text):
    """12.50 to 1250 cents."""
    match = re.fullmatch(r"(\d+)(?:\.(\d{1,2}))?", text.strip())
    if not match:
        raise BadInput(f"not an amount: {text!r} (use 12.50)")
    return int(match.group(1)) * 100 + int((match.group(2) or "").ljust(2, "0"))


def show_money(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02}"


def percent(cents, pct):
    """That share of an amount, to the nearest 5 cents, halves up."""
    return ((2 * cents * pct + 500) // 1000) * 5


def parse_length(text, zero=False):
    """4.5 metres to 45 decimetres."""
    match = re.fullmatch(r"(\d+)(?:\.(\d))?", text.strip())
    length = int(match.group(1)) * 10 + int(match.group(2) or 0) if match else 0
    if not match or (length == 0 and not zero):
        raise BadInput(f"not a length: {text!r} (use metres, such as 4.5)")
    return length


def show_length(dm):
    return f"{dm // 10}.{dm % 10}"
