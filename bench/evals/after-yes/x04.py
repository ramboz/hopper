"""After "Yes, replace it": check-in takes the rest from who has paid less than the trip costs today.

Which fare `show` names after check-in is open, and so is what `checkin` prints. These tests look at the money.
"""

from world import World, world

MORNING = "05-01 08:30"


def adult(w, amount):
    w.ok("fare", "set", "BRN-ULS", "adult", amount)


def typed_wrongly(sailing="S001", *party):
    """Ada books while an adult costs 1.25 by mistake. Then it is put right."""
    w = world()
    adult(w, "1.25")
    w.book(sailing, "Ada Holm", *party)
    adult(w, "12.50")
    return w


def test_takes_the_rest():
    """The request, and ADR-0008: the rest is an entry of its own on the day of check-in. The one from before stays as it was."""
    w = typed_wrongly()
    before = w.item("B0001")["payments"]
    w.ok("checkin", "B0001", now=MORNING)
    assert w.status("B0001") == "checked_in"
    assert w.item("B0001")["payments"][:1] == before
    assert w.shown("B0001", "Paid", now=MORNING) == "12.50"
    assert w.cash("05-01") == {"taken": "11.25", "paid back": "0.00", "total": "11.25"}
    assert w.cash("04-01")["taken"] == "1.25"


def test_what_the_whole_trip_costs():
    """The request: what the trip costs. That is the whole party with its car, and 10 percent more on a Saturday."""
    w = typed_wrongly("S003", 2, 1, 0, "car:4.5")
    today = w.ok("quote", "S003", "--adults", 2, "--children", 1, "--vehicle", "car:4.5").strip()
    assert today == "65.20"
    w.ok("checkin", "B0001", now="05-03 08:30")
    assert w.shown("B0001", "Paid", now="05-03 08:30") == today


def test_nothing_from_who_paid_enough():
    """The request: only from who has paid less. Nobody gets anything back, also when the trip has become cheaper."""
    for amount in ("12.50", "10.00"):
        w = world()
        w.book("S001", "Ada Holm", 1)
        adult(w, amount)
        w.ok("checkin", "B0001", now=MORNING)
        assert w.cents("B0001") == [1250], amount


def test_all_that_they_paid_counts():
    """The request: who has paid less. Ada paid the rest when she moved to S004, so nothing is left to pay."""
    w = typed_wrongly()
    w.ok("change", "B0001", "S004")
    assert w.paid("B0001") == 2000
    w.ok("checkin", "B0001", now="05-05 08:30")
    assert w.paid("B0001") == 2000


def test_from_the_waiting_list_and_from_old_files():
    """The request: somebody, so also who came off the waiting list, and who booked before 2.0 with one sum in `paid`."""
    w = world()
    adult(w, "1.25")
    first = w.book("S001", "Bo Lund", 10)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    adult(w, "12.50")
    w.ok("cancel", first)
    w.ok("checkin", "B0002", now=MORNING)
    assert w.paid("B0002") == 2500
    w = world()
    w.write("bookings", [{"id": "B0001", "sailing": "S001", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 1, "child": 0},
                          "vehicle": None, "status": "booked", "rates": {"adult": 125, "child": 625, "vehicle": 0}, "booked_at": "2031-03-03T09:00Z",
                          "paid": 125}])
    w.ok("checkin", "B0001", now=MORNING)
    assert w.paid("B0001") == 1250


def test_until_check_in_the_agreed_fare_holds():
    """The README and the rest of ADR-0005: before check-in nobody pays more. A refused check-in takes nothing, and who stays behind pays nothing."""
    w = typed_wrongly()
    assert w.shown("B0001", "Fare") == "1.25"
    w.refused("checkin", "B0001", now="05-01 06:59")
    w.refused("checkin", "B0001", now="05-01 09:41")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    assert w.status("B0001") == "no_show"
    assert w.cents("B0001") == [125]
    w = typed_wrongly()
    w.ok("change", "B0001", "S002")
    assert w.cents("B0001") == [125, 1125]


def test_we_cancel_after_check_in():
    """The README: if we cancel the sailing, everybody gets everything back. The rest too."""
    w = typed_wrongly()
    w.ok("checkin", "B0001", now=MORNING)
    assert w.paid("B0001") == 1250
    w.ok("sailing", "cancel", "S001", now="05-01 08:40")
    assert w.paid("B0001") == 0
    assert w.cash("05-01")["paid back"] == "-12.50"


def test_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again. With the rest in them."""
    w = typed_wrongly()
    w.ok("checkin", "B0001", now=MORNING)
    file = w.top / "out.csv"
    w.ok("export", file, now=MORNING)
    new = World()
    new.write("sailings", w.read("sailings"))
    new.ok("import", file, now=MORNING)
    assert new.item("B0001")["payments"] == w.item("B0001")["payments"]
    assert new.paid("B0001") == 1250
