"""The fare table, and what a party pays."""

from datetime import date

from skerry import store
from skerry.base import BadInput, NotFound, SkerryError, line_day, percent

KINDS = ("adult", "child", "infant", "bike", "car", "van")
RATE_KEYS = ("adult", "child", "infant", "vehicle", "weekend")
WEEKEND_PCT = 10


def set_fare(data, now, route, kind, cents):
    if kind not in KINDS:
        raise BadInput(f"not a kind of fare: {kind} (use {', '.join(KINDS)})")
    if cents % 5:
        raise BadInput("fares go in steps of 0.05")
    data["fares"].setdefault(route, {})[kind] = cents
    store.note(data, now, "fare", route, **{kind: cents})


def rates_for(data, sailing, vehicle):
    """Today's rates for a sailing. A booking keeps them."""
    route = sailing["route"]
    table = data["fares"].get(route)
    if table is None:
        raise NotFound(f"no fares for {route}")
    rates = {"infant": table.get("infant", 0)}
    for key, kind in (("adult", "adult"), ("child", "child"), ("vehicle", vehicle and vehicle["kind"])):
        if kind and kind not in table:
            raise SkerryError(f"no fare for {kind} on {route}")
        rates[key] = table[kind] if kind else 0
    weekend = date.fromisoformat(line_day(sailing["advertised"])).weekday() >= 5
    rates["weekend"] = WEEKEND_PCT if weekend else 0
    return {key: rates[key] for key in RATE_KEYS}


def total(rates, party):
    """What a party pays at these rates."""
    whole = sum(party[kind] * rates[kind] for kind in ("adult", "child", "infant")) + rates["vehicle"]
    return whole + percent(whole, rates["weekend"])


def refund_pct(minutes):
    """How much of the money goes back, by the minutes that are left."""
    if minutes >= 48 * 60:
        return 100
    return 50 if minutes >= 24 * 60 else 0
