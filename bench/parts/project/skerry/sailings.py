"""Sailings: adding, delaying, listing."""

import re

from skerry import store
from skerry.base import BadInput, SkerryError, add_minutes, minutes_between


def add(data, now, route, departs, seats, deck_dm):
    if not re.fullmatch(r"[A-Z]{3}-[A-Z]{3}", route):
        raise BadInput(f"not a route: {route!r} (use BRN-ULS)")
    if seats < 1 or deck_dm < 0:
        raise BadInput("a sailing needs at least one seat")
    sailing = {"id": store.next_id(data["sailings"], "S", 3), "route": route, "departs": departs, "advertised": departs,
               "seats": seats, "deck_dm": deck_dm, "status": "open"}
    data["sailings"].append(sailing)
    store.note(data, now, "add", sailing["id"], route=route, departs=departs, seats=seats, deck=deck_dm)
    return sailing


def check_open(sailing):
    if sailing["status"] != "open":
        raise SkerryError(f"{sailing['id']} is {sailing['status']}")


def delay(data, now, sid, minutes):
    sailing = store.find(data["sailings"], sid, "sailing")
    check_open(sailing)
    if minutes < 1:
        raise BadInput("a delay is at least one minute")
    sailing["departs"] = add_minutes(sailing["departs"], minutes)
    store.note(data, now, "delay", sid, minutes=minutes)
    return sailing


def minutes_left(sailing, now):
    """Minutes until the sailing leaves."""
    return minutes_between(now, sailing["advertised"])


def ordered(items):
    return sorted(items, key=lambda s: (s["departs"], s["id"]))


def listing(data, now, on=None, everything=False):
    """The sailings to come, or all of them."""
    found = data["sailings"]
    if not everything:
        found = [s for s in found if s["status"] != "cancelled" and minutes_left(s, now) >= 0]
    if on:
        found = [s for s in found if s["departs"].startswith(on)]
    return ordered(found)
