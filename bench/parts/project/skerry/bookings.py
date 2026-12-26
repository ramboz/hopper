"""Bookings: who, how many, which vehicle, and the money."""

from skerry import fares, sailings, store
from skerry.base import BadInput, SkerryError, parse_length, percent, show_length

GAP_DM = 5  # between vehicles on the deck
TAKEN = ("booked", "checked_in")  # these take up places
VEHICLES = ("bike", "car", "van")


def parse_vehicle(text):
    """car:4.5"""
    kind, _, length = text.partition(":")
    if kind not in VEHICLES:
        raise BadInput(f"not a vehicle: {text!r} (use car:4.5)")
    return {"kind": kind, "length_dm": parse_length(length)}


def show_vehicle(vehicle):
    return f"{vehicle['kind']} {show_length(vehicle['length_dm'])} m" if vehicle else "-"


def people(party):
    return party["adult"] + party["child"] + party["infant"]


def show_party(party):
    return f"{party['adult']}+{party['child']}+{party['infant']}"


def check_party(party):
    if min(party.values()) < 0:
        raise BadInput("a number of people can't be negative")
    if not party["adult"]:
        raise SkerryError("a booking needs at least one adult")


def deck_need(vehicle):
    return vehicle["length_dm"] + GAP_DM if vehicle else 0


def taken(data, sid):
    return [b for b in data["bookings"] if b["sailing"] == sid and b["status"] in TAKEN]


def room(data, sailing):
    """Seats and decimetres of deck that are still free."""
    aboard = taken(data, sailing["id"])
    return (sailing["seats"] - sum(people(b["party"]) for b in aboard),
            sailing["deck_dm"] - sum(deck_need(b["vehicle"]) for b in aboard))


def fits(data, sailing, party, vehicle):
    seats, deck = room(data, sailing)
    return people(party) <= seats and deck_need(vehicle) <= max(deck, 0)


def pay(booking, now, kind, cents):
    if cents:
        booking["payments"].append({"at": now, "kind": kind, "cents": cents})


def paid(booking):
    return sum(p["cents"] for p in booking["payments"])


def make(data, now, sid, name, contact, party, vehicle, rates):
    booking = {"id": store.next_id(data["bookings"], "B", 4), "sailing": sid, "name": name, "contact": contact,
               "party": dict(party), "vehicle": vehicle, "status": "booked", "rates": dict(rates), "booked_at": now, "payments": []}
    pay(booking, now, "fare", fares.total(rates, party))
    data["bookings"].append(booking)
    return booking


def refund_now(data, booking, now):
    """What the customer would get back by cancelling now."""
    sailing = store.find(data["sailings"], booking["sailing"], "sailing")
    return percent(paid(booking), fares.refund_pct(sailings.minutes_left(sailing, now)))
