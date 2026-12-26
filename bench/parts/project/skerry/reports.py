"""Lists and reports. Each returns lines of text."""

from skerry import bookings, sailings, store, waitlist
from skerry.base import show_length, show_money, show_time


def manifest(data, sid):
    sailing = store.find(data["sailings"], sid, "sailing")
    aboard = sorted(bookings.taken(data, sid), key=lambda b: (b["name"].casefold(), b["id"]))
    lines = [f"{sid}  {sailing['route']}  {show_time(sailing['departs'])}  {sailing['status']}"]
    for b in aboard:
        lines.append(f"{b['id']}  {b['name']}  {bookings.show_party(b['party'])}  {bookings.show_vehicle(b['vehicle'])}  {b['status']}")
    count = sum(bookings.people(b["party"]) for b in aboard)
    lines.append(f"{len(aboard)} bookings, {count} people, {sum(bool(b['vehicle']) for b in aboard)} vehicles")
    return lines


def load(data, first, last):
    """How full the sailings are that leave from the first to the last day."""
    lines = []
    for s in sailings.ordered(data["sailings"]):
        if s["status"] == "cancelled" or not first <= s["departs"] <= last + "T23:59Z":
            continue
        seats, deck = bookings.room(data, s)
        lines.append(f"{s['id']}  {show_time(s['departs'])}  {s['route']}  {s['seats'] - seats}/{s['seats']} people  "
                     f"{show_length(s['deck_dm'] - deck)}/{show_length(s['deck_dm'])} m  {len(waitlist.waiting(data, s['id']))} waiting")
    return lines


def cash(data, day):
    """The money that moved on a day."""
    moved = [p["cents"] for b in data["bookings"] for p in b["payments"] if p["at"][:10] == day]
    taken, back = sum(c for c in moved if c > 0), sum(c for c in moved if c < 0)
    return [day, *(f"{name:<12}{show_money(cents):>8}" for name, cents in (("taken", taken), ("paid back", back), ("total", taken + back)))]
