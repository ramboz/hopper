"""The files in the data folder."""

import json
import os
from pathlib import Path

from skerry.base import NotFound

LISTS = ("sailings", "bookings", "waitlist")


def upgrade_booking(booking):
    """Bookings from before 2.0 have no infants, no weekend rate, and one sum instead of payments."""
    booking["party"].setdefault("infant", 0)
    booking["rates"].setdefault("infant", 0)
    booking["rates"].setdefault("weekend", 0)
    if "payments" not in booking:
        booking["payments"] = [{"at": booking["booked_at"], "kind": "fare", "cents": booking.pop("paid")}]
    return booking


def load(folder):
    folder, data = Path(folder), {"journal": []}
    for name in (*LISTS, "fares"):
        path = folder / f"{name}.json"
        empty = {} if name == "fares" else []
        data[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty
    data["bookings"] = [upgrade_booking(b) for b in data["bookings"]]
    return data


def save(folder, data):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in (*LISTS, "fares"):
        path = folder / f"{name}.json"
        temp = folder / f"{name}.json.tmp"
        temp.write_text(json.dumps(data[name], indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temp, path)
    with open(folder / "journal.log", "a", encoding="utf-8") as out:
        out.writelines(line + "\n" for line in data["journal"])
    data["journal"] = []


def next_id(items, prefix, width):
    highest = max((int(item["id"][len(prefix):]) for item in items), default=0)
    return f"{prefix}{highest + 1:0{width}}"


def find(items, wanted, what):
    for item in items:
        if item["id"] == wanted:
            return item
    raise NotFound(f"no {what} {wanted}")


def note(data, now, action, subject, **figures):
    """A line for the journal. It is written when the data is saved."""
    data["journal"].append(" ".join([now, action, subject, *(f"{k}={v}" for k, v in figures.items())]))


def read_journal(folder):
    path = Path(folder) / "journal.log"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []
