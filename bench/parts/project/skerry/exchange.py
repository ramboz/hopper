"""Bookings to and from CSV files."""

import csv

from skerry import bookings, fares, store
from skerry.base import BadInput, SkerryError, parse_money, show_length, to_dt

COLUMNS = ("id", "sailing", "name", "contact", "adults", "children", "infants", "vehicle", "length", "status", "rates", "payments",
           "booked_at")
NEEDED = ("sailing", "name", "contact", "adults")
STATUSES = ("booked", "checked_in", "no_show", "cancelled")


def rates_text(rates):
    return " ".join(f"{key}={rates[key]}" for key in fares.RATE_KEYS)


def parse_rates(text):
    given = dict(part.split("=") for part in text.split())
    return {key: int(given.get(key, 0)) for key in fares.RATE_KEYS}


def payments_text(payments):
    return " ".join(f"{p['kind']}@{p['at']}={p['cents']}" for p in payments)


def parse_payments(text):
    found = []
    for part in text.split():
        kind, _, rest = part.partition("@")
        at, _, cents = rest.partition("=")
        to_dt(at)
        found.append({"at": at, "kind": kind, "cents": int(cents)})
    return found


def write_file(data, path):
    rows = sorted(data["bookings"], key=lambda b: b["id"])
    with open(path, "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(COLUMNS)
        for b in rows:
            v = b["vehicle"]
            writer.writerow([b["id"], b["sailing"], b["name"], b["contact"], b["party"]["adult"], b["party"]["child"], b["party"]["infant"],
                             v["kind"] if v else "", show_length(v["length_dm"]) if v else "", b["status"], rates_text(b["rates"]),
                             payments_text(b["payments"]), b["booked_at"]])
    return len(rows)


def _booking(data, now, row):
    """One line of the file as a booking."""
    row = {key: (value or "").strip() for key, value in row.items() if key}
    sailing = store.find(data["sailings"], row["sailing"], "sailing")
    party = {kind: int(row.get(column) or 0) for kind, column in (("adult", "adults"), ("child", "children"), ("infant", "infants"))}
    bookings.check_party(party)
    vehicle = None
    if row.get("vehicle"):
        vehicle = bookings.parse_vehicle(f"{row['vehicle']}:{row.get('length', '')}")
    if not row["name"]:
        raise SkerryError("no name")
    bid = row.get("id") or store.next_id(data["bookings"], "B", 4)
    if any(b["id"] == bid for b in data["bookings"]):
        raise SkerryError(f"{bid} is there already")
    int(bid[1:])
    status = row.get("status") or "booked"
    if status not in STATUSES:
        raise SkerryError(f"not a status: {status}")
    booking = {"id": bid, "sailing": sailing["id"], "name": row["name"], "contact": row["contact"], "party": party, "vehicle": vehicle,
               "status": status, "booked_at": row.get("booked_at") or now}
    to_dt(booking["booked_at"])
    if row.get("rates"):
        booking["rates"] = parse_rates(row["rates"])
        if row.get("payments"):
            booking["payments"] = parse_payments(row["payments"])
        elif row.get("paid"):
            booking["paid"] = parse_money(row["paid"])
        else:
            booking["payments"] = []
    elif row.get("payments") or row.get("paid"):
        raise SkerryError("money without rates")
    else:
        booking["rates"], booking["payments"] = fares.rates_for(data, sailing, vehicle), []
        bookings.pay(booking, now, "fare", fares.total(booking["rates"], party))
    return store.upgrade_booking(booking)


def read_file(data, now, path):
    """Adds the bookings of a file. Any fault stops all of it."""
    try:
        with open(path, encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            missing = [c for c in NEEDED if c not in (reader.fieldnames or [])]
            rows = [(reader.line_num, row) for row in reader]
    except OSError as error:
        raise BadInput(f"can't read {path}: {error.strerror}") from None
    if missing:
        raise BadInput(f"{path} has no column {', '.join(missing)}")
    for line, row in rows:
        try:
            booking = _booking(data, now, row)
        except (SkerryError, ValueError) as error:
            raise SkerryError(f"line {line}: {error}") from None
        data["bookings"].append(booking)
        store.note(data, now, "import", booking["id"], sailing=booking["sailing"], people=bookings.people(booking["party"]))
    return len(rows)
