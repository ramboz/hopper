"""What the staff do at the counter and on the pier."""

from skerry import bookings, fares, sailings, store, waitlist
from skerry.base import BadInput, SkerryError

CHECKIN_FROM, CHECKIN_UNTIL = 180, 20  # minutes before the boat leaves


def check_bookable(sailing, now):
    sailings.check_open(sailing)
    if sailings.minutes_left(sailing, now) < waitlist.LAST_BOOKING:
        raise SkerryError(f"booking for {sailing['id']} has ended")


def check_space(data, sailing, party, vehicle, now):
    """May this party get onto the sailing now?"""
    check_bookable(sailing, now)
    if waitlist.waiting(data, sailing["id"]):
        raise SkerryError(f"{sailing['id']} has a waiting list")
    if not bookings.fits(data, sailing, party, vehicle):
        raise SkerryError(f"{sailing['id']} is full")


def check_status(booking, status="booked"):
    if booking["status"] != status:
        raise SkerryError(f"{booking['id']} is {booking['status']}")


def book(data, now, sid, name, contact, party, vehicle, wait=False):
    """Returns ("booking", booking) or ("waiting", entry)."""
    if not name.strip():
        raise BadInput("a booking needs a name")
    bookings.check_party(party)
    sailing = store.find(data["sailings"], sid, "sailing")
    if wait:
        check_bookable(sailing, now)
    else:
        check_space(data, sailing, party, vehicle, now)
    rates = fares.rates_for(data, sailing, vehicle)
    if wait and (waitlist.waiting(data, sid) or not bookings.fits(data, sailing, party, vehicle)):
        return "waiting", waitlist.join(data, now, sid, name, contact, party, vehicle, rates)
    booking = bookings.make(data, now, sid, name, contact, party, vehicle, rates)
    store.note(data, now, "book", booking["id"], sailing=sid, people=bookings.people(party), cents=bookings.paid(booking))
    return "booking", booking


def change(data, now, bid, sid):
    """Moves a booking to another sailing. Returns what is to pay, and who came off the waiting list."""
    booking = store.find(data["bookings"], bid, "booking")
    check_status(booking)
    old = store.find(data["sailings"], booking["sailing"], "sailing")
    new = store.find(data["sailings"], sid, "sailing")
    if old is new:
        raise SkerryError(f"{bid} is on {sid} already")
    check_bookable(old, now)
    check_space(data, new, booking["party"], booking["vehicle"], now)
    rates = fares.rates_for(data, new, booking["vehicle"])
    difference = fares.total(rates, booking["party"]) - fares.total(booking["rates"], booking["party"])
    bookings.pay(booking, now, "change", difference)
    booking["sailing"], booking["rates"] = sid, rates
    store.note(data, now, "change", bid, **{"from": old["id"]}, to=sid, cents=difference)
    return difference, waitlist.promote(data, old["id"], now)


def cancel(data, now, bid):
    booking = store.find(data["bookings"], bid, "booking")
    check_status(booking)
    refund = bookings.refund_now(data, booking, now)
    _cancelled(data, now, booking, refund)
    return refund, waitlist.promote(data, booking["sailing"], now)


def _cancelled(data, now, booking, refund):
    bookings.pay(booking, now, "refund", -refund)
    booking["status"] = "cancelled"
    store.note(data, now, "cancel", booking["id"], sailing=booking["sailing"], people=bookings.people(booking["party"]), cents=-refund)


def cancel_sailing(data, now, sid):
    """Everybody gets everything back. Returns how many bookings, and how much."""
    sailing = store.find(data["sailings"], sid, "sailing")
    sailings.check_open(sailing)
    count = cents = 0
    for booking in bookings.taken(data, sid):
        refund = bookings.paid(booking)
        _cancelled(data, now, booking, refund)
        count, cents = count + 1, cents + refund
    waitlist.lapse(data, now, sid)
    sailing["status"] = "cancelled"
    store.note(data, now, "cancel-sailing", sid, bookings=count, cents=-cents)
    return count, cents


def close_sailing(data, now, sid):
    """Before the ropes come off: who hasn't checked in stays behind."""
    sailing = store.find(data["sailings"], sid, "sailing")
    sailings.check_open(sailing)
    for booking in bookings.taken(data, sid):
        if booking["status"] == "booked":
            booking["status"] = "no_show"
    waitlist.lapse(data, now, sid)
    sailing["status"] = "closed"
    store.note(data, now, "close", sid, aboard=sum(bookings.people(b["party"]) for b in bookings.taken(data, sid)))


def checkin(data, now, bid):
    booking = store.find(data["bookings"], bid, "booking")
    check_status(booking)
    sailing = store.find(data["sailings"], booking["sailing"], "sailing")
    sailings.check_open(sailing)
    left = sailings.minutes_left(sailing, now)
    if left > CHECKIN_FROM:
        raise SkerryError(f"check-in for {sailing['id']} is not open yet")
    if left < CHECKIN_UNTIL:
        raise SkerryError(f"check-in for {sailing['id']} has ended")
    booking["status"] = "checked_in"
    store.note(data, now, "checkin", bid, sailing=sailing["id"])
