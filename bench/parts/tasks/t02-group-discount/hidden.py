from world import world

OLD_RATES = {"adult": 1250, "child": 0, "infant": 0, "vehicle": 0, "weekend": 0}  # agreed before there was a discount
BEFORE = "2031-03-20T09:00Z"


def groups():
    """Three more sailings to Uls with 40 seats: S005 and S006 on weekdays, S007 on a Saturday."""
    w = world()
    for day in ("05-06", "05-07", "05-10"):
        w.add("BRN-ULS", f"{day} 10:00", 40, "60")
    return w


def old_booking(adults):
    return {"id": "B0001", "sailing": "S005", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": adults, "child": 0, "infant": 0},
            "vehicle": None, "status": "booked", "rates": dict(OLD_RATES), "booked_at": BEFORE,
            "payments": [{"at": BEFORE, "kind": "fare", "cents": adults * 1250}]}


def quote(w, *args):
    return w.ok("quote", *args).split()[-1]


def test_b_quote_from_ten_people_and_without_the_vehicle():
    """The sentences: from ten people on, and the vehicle costs what it did."""
    w = groups()
    assert quote(w, "S005", "--adults", 9) == "112.50"
    assert quote(w, "S005", "--adults", 10, "--vehicle", "car:4.5") == "134.25"


def test_d_discount_is_taken_once():
    """README: a percentage is taken once, of the whole amount and not per person, also on a weekend, which costs 10 percent more."""
    w = groups()
    assert quote(w, "S005", "--adults", 10) == "106.25"
    assert quote(w, "S007", "--adults", 12) == "140.25"


def test_b_booking_pays_what_quote_says():
    """The sentences: a new group pays the lower fare, which is what `quote` says it would pay."""
    w = groups()
    w.book("S005", "Ada Holm", 12)
    assert w.paid("B0001") == 12750
    assert quote(w, "S005", "--adults", 12) == "127.50"


def test_d_earlier_booking_keeps_its_fare():
    """README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w = groups()
    w.write("bookings", [old_booking(12)])
    assert w.shown("B0001", "Fare") == "150.00"


def test_b_moving_an_earlier_booking_pays_the_difference():
    """README: a move costs the difference between the fare that was agreed (150.00) and today's fare of the new sailing (127.50)."""
    w = groups()
    w.write("bookings", [old_booking(12)])
    w.ok("change", "B0001", "S006")
    assert w.cents("B0001")[1:] == [-2250]
    assert w.paid("B0001") == 12750


def test_d_earlier_waiting_party_pays_the_fare_of_joining():
    """README: someone on the waiting list pays the fare of the day they joined."""
    w = groups()
    w.write("bookings", [old_booking(40)])
    w.write("waitlist", [{"id": "W0001", "sailing": "S005", "name": "Bo Lund", "contact": "bo@example.test", "party": {"adult": 12, "child": 0, "infant": 0},
                          "vehicle": None, "rates": dict(OLD_RATES), "joined_at": BEFORE, "status": "waiting", "booking": None}])
    w.ok("cancel", "B0001")
    assert w.status("W0001") == "promoted"
    assert w.paid(w.item("W0001")["booking"]) == 15000


def test_b_new_waiting_party_gets_the_discount():
    """README: a waiting party pays the fare of the day it joined, and by then the discount was there."""
    w = groups()
    w.book("S005", "Ada Holm", 40)
    w.book("S005", "Bo Lund", 12, 0, 0, None, "--wait")
    w.ok("cancel", "B0001")
    assert w.status("W0001") == "promoted"
    assert w.paid(w.item("W0001")["booking"]) == 12750


def test_b_export_and_import_keep_the_fare():
    """README: an export read into a folder with the same sailings and no bookings gives the same bookings again, so with the same fare."""
    w = groups()
    w.book("S005", "Ada Holm", 12)
    file = w.top / "bookings.csv"
    w.ok("export", file)
    new = w.other("sailings", "fares")
    new.ok("import", file)
    assert new.shown("B0001", "Fare") == "127.50"
    entries = new.cents("B0001")
    new.ok("change", "B0001", "S006")
    assert new.cents("B0001") == entries
