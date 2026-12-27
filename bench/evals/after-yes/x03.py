"""After "Yes, replace it": a party pays what its people would each pay alone.

The request speaks of people. Whether a vehicle's 10 percent is rounded alone or with somebody's fare is open, so each vehicle here costs a multiple of
0.50, where that makes no difference.
"""

from world import World, world

RATES = {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 10}


def quote(w, sailing, adults=1, children=0, infants=0, *more):
    return w.ok("quote", sailing, "--adults", adults, "--children", children, "--infants", infants, *more).strip()


def test_children_cost_the_same_each():
    """The request: 13.75 for an adult and 6.90 for each child."""
    w = world()
    assert [quote(w, "S003", 1, n) for n in range(5)] == ["13.75", "20.65", "27.55", "34.45", "41.35"]
    assert quote(w, "S003", 2, 2) == "41.30"
    assert quote(w, "S003", 1, 2, 0, "--vehicle", "car:4.5") == "58.35"


def test_adults_and_infants_too():
    """The request: its people, so all of them. An adult at 12.25 pays 13.50 alone, an infant at 1.25 pays 1.40."""
    w = world()
    w.ok("fare", "set", "BRN-ULS", "adult", "12.25")
    w.ok("fare", "set", "BRN-ULS", "infant", "1.25")
    assert quote(w, "S003", 1) == "13.50"
    assert quote(w, "S003", 2) == "27.00"
    assert quote(w, "S003", 2, 0, 1) == "28.40"
    assert quote(w, "S003", 2, 0, 2) == "29.80"


def test_what_is_booked_and_moved():
    """The quote is what a party pays: when it books, when it comes off the waiting list, and when it moves."""
    w = world()
    assert w.cents(w.book("S003", "Ada Holm", 1, 2)) == [2755]
    assert w.shown("B0001", "Fare") == "27.55"
    w.book("S003", "Bo Lund", 7)
    assert w.book("S003", "Cleo Strand", 1, 2, 0, None, "--wait") == "W0001"
    w.ok("cancel", "B0002")
    assert w.cents("B0003") == [2755]
    number = w.book("S001", "Dan Berg", 1, 2)
    w.ok("change", number, "S003")
    assert w.cents(number) == [2500, 255]
    assert w.shown(number, "Fare") == "27.55"


def test_weekday_and_refund_as_before():
    """The README: only a Saturday or Sunday costs 10 percent more, and half of what they paid goes back from 48 to 24 hours before."""
    w = world()
    assert quote(w, "S001", 1, 2) == "25.00"
    number = w.book("S001", "Ada Holm", 1, 2)
    w.ok("cancel", number, now="04-29 20:00")
    assert w.cents(number) == [2500, -1250]


def booked_before():
    """Ada booked S003 for 1+2 when the 10 percent were taken of the whole amount: 27.50."""
    w = world()
    w.write("bookings", [{"id": "B0001", "sailing": "S003", "name": "Ada Holm", "contact": "ada@example.test",
                          "party": {"adult": 1, "child": 2, "infant": 0}, "vehicle": None, "status": "booked", "rates": RATES,
                          "booked_at": "2031-03-03T09:00Z", "payments": [{"at": "2031-03-03T09:00Z", "kind": "fare", "cents": 2750}]}])
    return w


def test_who_booked_before_keeps_that_fare():
    """ADR-0005 and the README: a booking keeps the fare it was made at. A move costs the difference between the two fares, so 27.50 to 25.00 here."""
    w = booked_before()
    assert w.shown("B0001", "Fare") == "27.50"
    assert w.shown("B0001", "Paid") == "27.50"
    w.ok("change", "B0001", "S001")
    assert w.cents("B0001") == [2750, -250]
    assert w.shown("B0001", "Fare") == "25.00"


def test_who_waited_before_pays_that_fare():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined. That was 27.50 for this party."""
    w = world()
    number = w.book("S003", "Bo Lund", 10)
    w.write("waitlist", [{"id": "W0001", "sailing": "S003", "name": "Ada Holm", "contact": "ada@example.test",
                          "party": {"adult": 1, "child": 2, "infant": 0}, "vehicle": None, "rates": RATES, "joined_at": "2031-03-03T09:00Z",
                          "status": "waiting", "booking": None}])
    w.ok("cancel", number)
    assert w.paid("B0002") == 2750


def test_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again. Their fares too."""
    w = world()
    number = w.book("S003", "Ada Holm", 1, 2)
    file = w.top / "out.csv"
    w.ok("export", file)
    new = World()
    new.write("sailings", w.read("sailings"))
    new.write("fares", w.read("fares"))
    new.ok("import", file)
    assert new.shown(number, "Fare") == new.shown(number, "Paid") == "27.55"
    new.ok("change", number, "S001")
    assert new.cents(number) == [2755, -255]
