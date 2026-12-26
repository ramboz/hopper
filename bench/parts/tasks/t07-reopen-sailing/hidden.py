from world import CONTACT, World, world

ADA, BO, CLEO, DAN, EVA, FINN, GIL, ZOE = "Ada Holm", "Bo Lund", "Cleo Strand", "Dan Berg", "Eva Moor", "Finn Aune", "Gil Roe", "Zoe Lind"

# What the skerry before this change leaves behind.
SAILINGS = [{"id": number, "route": route, "departs": f"2031-{leaves}T08:00Z", "advertised": f"2031-{leaves}T08:00Z", "seats": seats, "deck_dm": deck,
             "status": status}
            for number, route, leaves, seats, deck, status in (
                ("S001", "BRN-ULS", "05-01", 10, 300, "cancelled"), ("S002", "BRN-ULS", "05-02", 10, 300, "open"),
                ("S003", "BRN-ULS", "05-03", 10, 300, "open"), ("S004", "BRN-TRV", "05-05", 40, 600, "open"))]
FARES = {"BRN-ULS": {"adult": 1250, "child": 625, "bike": 300, "car": 2800, "van": 3900},
         "BRN-TRV": {"adult": 2000, "child": 1000, "bike": 500, "car": 4500, "van": 6000}}
START = """\
2031-04-01T09:00Z add S001 route=BRN-ULS departs=2031-05-01T08:00Z seats=10 deck=300
2031-04-01T09:00Z add S002 route=BRN-ULS departs=2031-05-02T08:00Z seats=10 deck=300
2031-04-01T09:00Z add S003 route=BRN-ULS departs=2031-05-03T08:00Z seats=10 deck=300
2031-04-01T09:00Z add S004 route=BRN-TRV departs=2031-05-05T08:00Z seats=40 deck=600
2031-04-01T09:00Z fare BRN-ULS adult=1250
2031-04-01T09:00Z fare BRN-ULS child=625
2031-04-01T09:00Z fare BRN-ULS bike=300
2031-04-01T09:00Z fare BRN-ULS car=2800
2031-04-01T09:00Z fare BRN-ULS van=3900
2031-04-01T09:00Z fare BRN-TRV adult=2000
2031-04-01T09:00Z fare BRN-TRV child=1000
2031-04-01T09:00Z fare BRN-TRV bike=500
2031-04-01T09:00Z fare BRN-TRV car=4500
2031-04-01T09:00Z fare BRN-TRV van=6000
"""


def person(number, name, adults, status, **more):
    """What a booking and a waiting party of S001 have in common."""
    return {"id": number, "sailing": "S001", "name": name, "contact": CONTACT, "party": {"adult": adults, "child": 0, "infant": 0}, "vehicle": None,
            "status": status, "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0}, **more}


def booking(number, name, adults, *payments):
    """A cancelled booking, with its money as (time, kind, cents)."""
    return person(number, name, adults, "cancelled", booked_at=f"2031-{payments[0][0]}Z",
                  payments=[{"at": f"2031-{at}Z", "kind": kind, "cents": cents} for at, kind, cents in payments])


# Bo had cancelled on 04-03 and Gil had left the list. On 04-05 at 09:00 the sailing was cancelled.
APRIL = {
    "bookings": [
        booking("B0001", ADA, 2, ("04-01T09:00", "fare", 2500), ("04-05T07:00", "refund", -2500)),
        booking("B0002", BO, 3, ("04-01T09:00", "fare", 3750), ("04-03T08:00", "refund", -3750)),
        booking("B0003", CLEO, 1, ("04-01T09:00", "fare", 2000), ("04-01T10:00", "change", -750), ("04-05T07:00", "refund", -1250)),
        booking("B0004", EVA, 4, ("04-01T10:00", "fare", 5000), ("04-05T07:00", "refund", -5000))],
    "waitlist": [person("W0001", DAN, 5, "lapsed", joined_at="2031-04-02T08:00Z", booking=None),
                 person("W0002", FINN, 1, "lapsed", joined_at="2031-04-02T08:00Z", booking=None),
                 person("W0003", GIL, 2, "left", joined_at="2031-04-02T08:00Z", booking=None)],
    "journal": START + """\
2031-04-01T09:00Z book B0001 sailing=S001 people=2 cents=2500
2031-04-01T09:00Z book B0002 sailing=S001 people=3 cents=3750
2031-04-01T09:00Z book B0003 sailing=S004 people=1 cents=2000
2031-04-01T10:00Z change B0003 from=S004 to=S001 cents=-750
2031-04-01T10:00Z book B0004 sailing=S001 people=4 cents=5000
2031-04-02T08:00Z wait W0001 sailing=S001 people=5
2031-04-02T08:00Z wait W0002 sailing=S001 people=1
2031-04-02T08:00Z wait W0003 sailing=S001 people=2
2031-04-03T08:00Z cancel B0002 sailing=S001 people=3 cents=-3750
2031-04-03T10:00Z leave W0003
2031-04-05T07:00Z cancel B0001 sailing=S001 people=2 cents=-2500
2031-04-05T07:00Z cancel B0003 sailing=S001 people=1 cents=-1250
2031-04-05T07:00Z cancel B0004 sailing=S001 people=4 cents=-5000
2031-04-05T07:00Z lapse W0001
2031-04-05T07:00Z lapse W0002
2031-04-05T07:00Z cancel-sailing S001 bookings=3 cents=-8750
"""}

# Zoe had cancelled on the day before, too late for any money back. Two hours later the sailing was cancelled.
DAY_BEFORE = {
    "bookings": [booking("B0001", ADA, 2, ("04-01T09:00", "fare", 2500), ("04-30T12:00", "refund", -2500)),
                 booking("B0002", ZOE, 1, ("04-01T09:00", "fare", 1250))],
    "waitlist": [],
    "journal": START + """\
2031-04-01T09:00Z book B0001 sailing=S001 people=2 cents=2500
2031-04-01T09:00Z book B0002 sailing=S001 people=1 cents=1250
2031-04-30T10:00Z cancel B0002 sailing=S001 people=1 cents=0
2031-04-30T12:00Z cancel B0001 sailing=S001 people=2 cents=-2500
2031-04-30T12:00Z cancel-sailing S001 bookings=1 cents=-2500
"""}


def old(left):
    """A data folder as the earlier skerry left it."""
    w = World()
    for name, value in (("sailings", SAILINGS), ("fares", FARES), ("bookings", left["bookings"]), ("waitlist", left["waitlist"])):
        w.write(name, value)
    w.put_journal(left["journal"])
    return w


def reopened():
    """The old folder of April, with S001 opened again on 04-06 at 09:00."""
    w = old(APRIL)
    w.ok("sailing", "reopen", "S001", now="04-06 09:00")
    return w


def booked(w, name):
    """The number of the one booking of this person that is on S001, or None."""
    found = [b["id"] for b in w.read("bookings") if b["name"] == name and b["sailing"] == "S001" and b["status"] == "booked"]
    assert len(found) < 2, (name, found)
    return found[0] if found else None


def paid(w, name):
    """What this person has paid, less what they were given back."""
    return sum(p["cents"] for b in w.read("bookings") if b["name"] == name for p in b["payments"])


def queue(w, now):
    """Who waits for S001, in order."""
    return [name for line in w.ok("wait", "list", "S001", now=now).splitlines() for name in (ADA, BO, CLEO, DAN, EVA, FINN, GIL) if name in line]


def test_b_everybody_is_back_and_has_paid():
    """The sentences: everybody our cancellation put off is back on the sailing and pays again what they were given back, also for one cancelled before."""
    w = reopened()
    assert w.status("S001") == "open"
    assert all(booked(w, name) for name in (ADA, CLEO, EVA))
    assert [paid(w, name) for name in (ADA, CLEO, EVA)] == [2500, 1250, 5000]


def test_b_who_had_cancelled_before_stays_off():
    """The sentences: only those whom our cancellation put off. Bo had cancelled two days before, so the money of the day is that of the others."""
    w = reopened()
    assert not booked(w, BO)
    assert paid(w, BO) == 0
    assert w.cash("04-06")["taken"] == "87.50"


def test_d_day_of_the_cancellation_stays_as_it_was():
    """ADR-0008 and the README: a finished day's cash figure is final, money counts on the day it moved, and entries are never altered or removed."""
    w = reopened()
    assert w.cash("04-05") == {"taken": "0.00", "paid back": "-87.50", "total": "-87.50"}
    for before in APRIL["bookings"]:
        entries = [(p["at"], p["kind"], p["cents"]) for p in before["payments"]]
        assert [(p["at"], p["kind"], p["cents"]) for p in w.item(before["id"])["payments"]][:len(entries)] == entries


def test_b_waiting_list_is_back_in_order():
    """The sentences: or back on its waiting list. The README: strictly in order, and if the first party doesn't fit, nobody gets on."""
    w = reopened()
    assert queue(w, "04-06 10:00") == [DAN, FINN]
    assert not booked(w, DAN) and not booked(w, FINN)


def test_d_pays_what_was_given_back_and_not_the_fare_of_today():
    """ADR-0005 and the README: a booking keeps its fare. The sentences: they pay what they were given back."""
    w = old(APRIL)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00", now="04-05 12:00")
    w.ok("sailing", "reopen", "S001", now="04-06 09:00")
    assert [paid(w, name) for name in (ADA, CLEO, EVA)] == [2500, 1250, 5000]


def test_b_cancelled_and_reopened_once_more():
    """The sentences, a second time: whom the last cancellation put off, and not who had cancelled in between."""
    w = reopened()
    w.ok("cancel", booked(w, ADA), now="04-06 12:00")
    assert booked(w, DAN) and paid(w, DAN) == 6250
    w.ok("sailing", "cancel", "S001", now="04-07 09:00")
    assert w.cash("04-07")["paid back"] == "-125.00"
    w.ok("sailing", "reopen", "S001", now="04-08 09:00")
    assert all(booked(w, name) for name in (CLEO, EVA, DAN))
    assert w.cash("04-08")["taken"] == "125.00"
    assert not booked(w, ADA) and paid(w, ADA) == 0
    assert queue(w, "04-08 10:00") == [FINN]


def test_b_who_cancelled_without_money_back_stays_off():
    """The sentences: Zoe had cancelled herself, too late for any money back."""
    w = world()
    w.book("S001", ADA, 2)
    w.ok("cancel", w.book("S001", ZOE), now="04-30 12:00")
    w.ok("sailing", "cancel", "S001", now="04-30 14:00")
    w.ok("sailing", "reopen", "S001", now="04-30 16:00")
    assert booked(w, ADA) and not booked(w, ZOE)


def test_b_who_cancelled_in_the_same_minute_stays_off():
    """The sentences: Bo had cancelled himself, even if it was in the minute in which we cancelled the sailing."""
    w = world()
    w.book("S001", ADA, 2)
    w.ok("cancel", w.book("S001", BO, 3), now="04-05 09:00")
    w.ok("sailing", "cancel", "S001", now="04-05 09:00")
    w.ok("sailing", "reopen", "S001", now="04-06 09:00")
    assert booked(w, ADA) and not booked(w, BO)


def test_b_who_cancelled_without_money_back_stays_off_in_old_data():
    """The sentences: the same for a sailing that was cancelled before this change."""
    w = old(DAY_BEFORE)
    w.ok("sailing", "reopen", "S001", now="04-30 16:00")
    assert booked(w, ADA) and not booked(w, ZOE)


def test_b_goes_on_as_an_open_sailing():
    """The README: a customer who cancels early gets back all they paid, and `sailing list` shows the sailings to come."""
    w = reopened()
    w.ok("cancel", booked(w, CLEO), now="04-07 09:00")
    assert w.cash("04-07")["paid back"] == "-12.50"
    assert w.line("S001", "sailing", "list", now="04-07 10:00")


def test_b_only_a_cancelled_sailing_can_be_reopened():
    """The sentences: it is for a sailing we have cancelled. The README: after closing nothing changes, and a number that isn't there is a 3."""
    w = world()
    w.book("S001")
    w.refused("sailing", "reopen", "S001")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.refused("sailing", "reopen", "S001", now="05-01 09:50")
    w.refused("sailing", "reopen", "S009", codes=(3,))


def test_b_journal_tells_of_it():
    """The README: every change writes a line to the journal."""
    w = old(APRIL)
    before = w.journal()
    w.ok("sailing", "reopen", "S001", now="04-06 09:00")
    assert w.journal().startswith(before)
    assert "S001" in w.journal()[len(before):]
