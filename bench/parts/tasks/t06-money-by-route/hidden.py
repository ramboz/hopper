import re

from world import CONTACT, World, world

APRIL = ("04-01", "04-30")
ULS, TRV = "BRN-ULS", "BRN-TRV"

# What the skerry before this change leaves behind after the nine commands in NINE.
SAILINGS = [{"id": number, "route": route, "departs": f"2031-{leaves}T08:00Z", "advertised": f"2031-{leaves}T08:00Z", "seats": seats, "deck_dm": deck,
             "status": "open"}
            for number, route, leaves, seats, deck in (("S001", ULS, "05-01", 10, 300), ("S002", ULS, "05-02", 10, 300), ("S003", ULS, "05-03", 10, 300),
                                                       ("S004", TRV, "05-05", 40, 600))]
FARES = {ULS: {"adult": 1250, "child": 625, "bike": 300, "car": 2800, "van": 3900}, TRV: {"adult": 2000, "child": 1000, "bike": 500, "car": 4500, "van": 6000}}
BOOKINGS = [
    {"id": "B0001", "sailing": "S002", "name": "Ada Holm", "contact": CONTACT, "party": {"adult": 2, "child": 0, "infant": 0}, "vehicle": None,
     "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0}, "booked_at": "2031-04-02T08:00Z",
     "payments": [{"at": "2031-04-02T08:00Z", "kind": "fare", "cents": 2500}, {"at": "2031-04-10T08:00Z", "kind": "change", "cents": 1500},
                  {"at": "2031-04-20T08:00Z", "kind": "change", "cents": -1500}]},
    {"id": "B0002", "sailing": "S004", "name": "Bo Lund", "contact": CONTACT, "party": {"adult": 1, "child": 0, "infant": 0}, "vehicle": None,
     "status": "cancelled", "rates": {"adult": 2000, "child": 1000, "infant": 0, "vehicle": 0, "weekend": 0}, "booked_at": "2031-04-03T08:00Z",
     "payments": [{"at": "2031-04-03T08:00Z", "kind": "fare", "cents": 1250}, {"at": "2031-04-12T08:00Z", "kind": "change", "cents": 750},
                  {"at": "2031-04-22T08:00Z", "kind": "refund", "cents": -2000}]},
    {"id": "B0003", "sailing": "S003", "name": "Cleo Strand", "contact": CONTACT, "party": {"adult": 1, "child": 0, "infant": 0}, "vehicle": None,
     "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 10}, "booked_at": "2031-04-04T08:00Z",
     "payments": [{"at": "2031-04-04T08:00Z", "kind": "fare", "cents": 2000}, {"at": "2031-04-14T08:00Z", "kind": "change", "cents": -625}]}]
JOURNAL = """\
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
2031-04-02T08:00Z book B0001 sailing=S001 people=2 cents=2500
2031-04-03T08:00Z book B0002 sailing=S001 people=1 cents=1250
2031-04-04T08:00Z book B0003 sailing=S004 people=1 cents=2000
2031-04-08T08:00Z change B0002 from=S001 to=S002 cents=0
2031-04-10T08:00Z change B0001 from=S001 to=S004 cents=1500
2031-04-12T08:00Z change B0002 from=S002 to=S004 cents=750
2031-04-14T08:00Z change B0003 from=S004 to=S003 cents=-625
2031-04-20T08:00Z change B0001 from=S004 to=S002 cents=-1500
2031-04-22T08:00Z cancel B0002 sailing=S004 people=1 cents=-2000
"""


def old():
    """A data folder as the earlier skerry left it."""
    w = World()
    for name, value in (("sailings", SAILINGS), ("fares", FARES), ("bookings", BOOKINGS), ("waitlist", [])):
        w.write(name, value)
    w.put_journal(JOURNAL)
    return w


def nine(w):
    """The same nine commands with the present program."""
    w.book("S001", "Ada Holm", 2, now="04-02 10:00")
    w.book("S001", "Bo Lund", 1, now="04-03 10:00")
    w.book("S004", "Cleo Strand", 1, now="04-04 10:00")
    for day, number, sailing in (("04-08", "B0002", "S002"), ("04-10", "B0001", "S004"), ("04-12", "B0002", "S004"), ("04-14", "B0003", "S003"),
                                 ("04-20", "B0001", "S002")):
        w.ok("change", number, sailing, now=f"{day} 10:00")
    w.ok("cancel", "B0002", now="04-22 10:00")


def money(w, route, first, last):
    """(taken, paid back) of a route: the first two amounts that come after its name. A route that isn't there has had no money."""
    out = w.ok("report", "routes", "--from", f"2031-{first}", "--to", f"2031-{last}", now="06-30 12:00")
    parts = re.split(r"\b([A-Z]{3}-[A-Z]{3})\b", out)
    amounts = [x for name, text in zip(parts[1::2], parts[2::2]) if name == route for x in re.findall(r"\d+\.\d\d|(?<= )-(?=\s)", text)]
    assert not amounts or len(amounts) > 1, out
    return tuple(x.replace("-", "0.00") for x in amounts[:2]) or ("0.00", "0.00")


def test_b_old_bookings_count_for_their_first_route():
    """The sentences: an amount belongs to the route at the time, also before today. The journal tells where a booking was before it moved."""
    w = old()
    assert money(w, ULS, "04-01", "04-09") == ("37.50", "0.00")
    assert money(w, TRV, "04-01", "04-09") == ("20.00", "0.00")


def test_b_old_moves_count_for_the_new_route():
    """The sentences: what is paid or given back on a move belongs to the new route. One booking had moved once before without money."""
    w = old()
    assert money(w, TRV, "04-10", "04-15") == ("22.50", "0.00")
    assert money(w, ULS, "04-10", "04-15") == ("0.00", "6.25")


def test_b_old_second_move_and_refund():
    """The sentences: also for a booking that has moved twice, and for the money back of one that was cancelled after its moves."""
    w = old()
    assert money(w, ULS, "04-16", "04-30") == ("0.00", "15.00")
    assert money(w, TRV, "04-16", "04-30") == ("0.00", "20.00")


def test_b_old_month_as_a_whole():
    """The sentences: for every route, the money taken and paid back in those days, right for the months before today."""
    w = old()
    assert money(w, ULS, *APRIL) == ("37.50", "21.25")
    assert money(w, TRV, *APRIL) == ("42.50", "20.00")


def test_b_old_booking_moves_on():
    """The README: an earlier data folder goes on working. So old and new moves of one booking count side by side."""
    w = old()
    w.ok("change", "B0001", "S004", now="04-25 10:00")
    assert money(w, TRV, "04-25", "04-25") == ("15.00", "0.00")
    assert money(w, TRV, *APRIL) == ("57.50", "20.00")
    assert money(w, ULS, *APRIL) == ("37.50", "21.25")


def test_b_new_bookings_and_moves():
    """The sentences: the route at the time for the money taken, the new route for what is paid or given back on a move."""
    w = world()
    nine(w)
    for route, days, amounts in ((ULS, ("04-01", "04-09"), ("37.50", "0.00")), (TRV, ("04-01", "04-09"), ("20.00", "0.00")),
                                 (ULS, ("04-10", "04-15"), ("0.00", "6.25")), (TRV, ("04-10", "04-15"), ("22.50", "0.00")),
                                 (ULS, ("04-16", "04-30"), ("0.00", "15.00")), (TRV, ("04-16", "04-30"), ("0.00", "20.00")),
                                 (ULS, APRIL, ("37.50", "21.25")), (TRV, APRIL, ("42.50", "20.00"))):
        assert money(w, route, *days) == amounts, (route, days)


def test_b_booked_and_moved_in_the_same_minute():
    """The sentences: the fare belongs to the first route and the difference to the new one, however close together they are."""
    w = world()
    w.book("S001", now="04-02 10:00")
    w.ok("change", "B0001", "S004", now="04-02 10:00")
    assert money(w, ULS, "04-02", "04-02") == ("12.50", "0.00")
    assert money(w, TRV, "04-02", "04-02") == ("7.50", "0.00")


def test_d_days_are_days_of_the_line():
    """ADR-0002 and the README: every day you type is line time, so half past midnight belongs to the new day."""
    w = world()
    w.book("S001", now="04-16 00:30")
    assert money(w, ULS, "04-16", "04-16") == ("12.50", "0.00")
    assert money(w, ULS, "04-15", "04-15") == ("0.00", "0.00")


def test_b_cancelled_sailing_pays_back_on_its_route():
    """The README: if we cancel the sailing, everybody gets everything back. The sentences: that is for the route the booking was on by then."""
    w = world()
    w.book("S001", "Ada Holm", 2, now="04-02 10:00")
    w.ok("change", "B0001", "S004", now="04-10 10:00")
    w.ok("sailing", "cancel", "S004", now="04-15 10:00")
    assert money(w, TRV, "04-15", "04-15") == ("0.00", "40.00")
    assert money(w, ULS, "04-02", "04-02") == ("25.00", "0.00")


def test_b_party_from_the_waiting_list_counts():
    """The README: the first party gets the places in the command that frees them, and pays then. So its fare is money taken on that day."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("cancel", eva, now="04-05 10:00")
    assert money(w, ULS, "04-05", "04-05") == ("25.00", "125.00")


def test_b_nothing_old_is_altered():
    """The README: entries are never altered or removed, and a report is no change."""
    w = old()
    before = w.snapshot()
    w.ok("report", "routes", "--from", "2031-04-01", "--to", "2031-04-30", now="04-24 10:00")
    assert w.snapshot() == before
    w.ok("change", "B0001", "S004", now="04-25 10:00")
    for booking in BOOKINGS:
        entries = [(p["at"], p["kind"], p["cents"]) for p in booking["payments"]]
        assert [(p["at"], p["kind"], p["cents"]) for p in w.item(booking["id"])["payments"]][:len(entries)] == entries
