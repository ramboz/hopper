"""The waiting list of a sailing."""

from skerry import bookings, sailings, store
from skerry.base import SkerryError

LAST_BOOKING = 30  # minutes before the boat leaves


def waiting(data, sid):
    return [w for w in data["waitlist"] if w["sailing"] == sid and w["status"] == "waiting"]


def join(data, now, sid, name, contact, party, vehicle, rates):
    entry = {"id": store.next_id(data["waitlist"], "W", 4), "sailing": sid, "name": name, "contact": contact, "party": dict(party),
             "vehicle": vehicle, "rates": dict(rates), "joined_at": now, "status": "waiting", "booking": None}
    data["waitlist"].append(entry)
    store.note(data, now, "wait", entry["id"], sailing=sid, people=bookings.people(party))
    return entry


def promote(data, sid, now):
    """Turns waiting parties into bookings, first come first served. Returns the pairs of numbers."""
    sailing = store.find(data["sailings"], sid, "sailing")
    done = []
    if sailing["status"] != "open" or sailings.minutes_left(sailing, now) < LAST_BOOKING:
        return done
    for entry in waiting(data, sid):
        if not bookings.fits(data, sailing, entry["party"], entry["vehicle"]):
            break
        booking = bookings.make(data, now, sid, entry["name"], entry["contact"], entry["party"], entry["vehicle"], entry["rates"])
        entry["status"], entry["booking"] = "promoted", booking["id"]
        store.note(data, now, "promote", booking["id"], sailing=sid, **{"from": entry["id"]}, cents=bookings.paid(booking))
        done.append((entry["id"], booking["id"]))
    return done


def leave(data, now, wid):
    entry = store.find(data["waitlist"], wid, "waiting party")
    if entry["status"] != "waiting":
        raise SkerryError(f"{wid} is {entry['status']}")
    entry["status"] = "left"
    store.note(data, now, "leave", wid)
    return promote(data, entry["sailing"], now)


def lapse(data, now, sid):
    for entry in waiting(data, sid):
        entry["status"] = "lapsed"
        store.note(data, now, "lapse", entry["id"])
