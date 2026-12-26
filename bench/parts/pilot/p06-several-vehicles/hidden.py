import re

from world import world

BOTH = ("--vehicle", "car:4.5", "--vehicle", "bike:2.0")
OLD = {"id": "B0001", "sailing": "S001", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 1, "child": 0, "infant": 0},
       "vehicle": {"kind": "car", "length_dm": 45}, "status": "booked",
       "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 2800, "weekend": 0}, "booked_at": "2031-03-20T08:00Z",
       "payments": [{"at": "2031-03-20T08:00Z", "kind": "fare", "cents": 4050}]}
OLD_CSV = """id,sailing,name,contact,adults,children,infants,vehicle,length,status,rates,payments,booked_at
B0001,S001,Ada Holm,ada@example.test,1,0,0,car,4.5,booked,adult=1250 child=625 infant=0 vehicle=2800 weekend=0,fare@2031-03-20T08:00Z=4050,2031-03-20T08:00Z
"""


def book_both(w, sailing="S001", *more):
    return w.book(sailing, "Ada Holm", 1, 0, 0, None, *BOTH, *more)


def names(text, *lengths):
    """Are these lengths in it, as numbers of their own?"""
    return all(re.search(rf"(?<![\d.]){re.escape(x)}(?!\d)", text) for x in lengths)


def test_b_pays_for_both():
    """The sentence, with the fare table: 12.50 + 28.00 + 3.00."""
    w = world()
    assert "43.50" in w.ok("quote", "S001", "--adults", 1, *BOTH)
    assert w.paid(book_both(w)) == 4350


def test_d_each_vehicle_has_its_gap():
    """ADR-0012 and the README: each vehicle takes its own length plus 0.5 m, so these two need 7.5 m."""
    w = world()
    short, enough = w.add("BRN-ULS", "05-06 10:00", 10, "7.4"), w.add("BRN-ULS", "05-07 10:00", 10, "7.5")
    w.refused(*w.booking(short, "Ada Holm", 1, 0, 0, None, *BOTH))
    book_both(w, enough)


def test_b_both_come_along_from_the_waiting_list():
    """The sentence, for a party that waits first: it becomes the booking that it asked for."""
    w = world()
    w.book("S001", "Bo Lund", 10)
    assert book_both(w, "S001", "--wait") == "W0001"
    w.ok("cancel", "B0001")
    assert names(w.ok("show", "B0002"), "4.5", "2.0")
    assert w.paid("B0002") == 4350


def test_b_both_survive_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again."""
    w = world()
    book_both(w)
    w.ok("export", w.top / "out.csv")
    new = w.other("sailings")
    new.ok("import", w.top / "out.csv")
    assert names(new.ok("show", "B0001"), "4.5", "2.0")
    assert "43.50" in new.shown("B0001", "Fare")


def test_b_bookings_from_before_still_work():
    """The bookings and exports that are there already have one vehicle. Its deck still counts, 4.5 m and 0.5 m."""
    from_json = world()
    from_json.write("bookings", [OLD])
    from_csv = world()
    (from_csv.top / "old.csv").write_text(OLD_CSV, encoding="utf-8")
    from_csv.ok("import", from_csv.top / "old.csv")
    for w in (from_json, from_csv):
        assert names(w.ok("show", "B0001"), "4.5")
        assert names(w.line("B0001", "manifest", "S001"), "4.5")
        assert " 5.0/30.0 m" in w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01")
        w.ok("change", "B0001", "S004")
        assert w.cents("B0001") == [4050, 2450]


def test_b_manifest_shows_and_counts_both():
    """The sentence, on the list of who and what is aboard."""
    w = world()
    book_both(w)
    out = w.ok("manifest", "S001")
    assert names(out, "4.5", "2.0")
    assert re.search(r"\b2 vehicles", out)


def test_b_moving_pays_the_difference_for_both():
    """The README: today's fare of the new sailing holds, 70.00 against 43.50."""
    w = world()
    book_both(w)
    w.ok("change", "B0001", "S004")
    assert w.cents("B0001")[-1] == 2650
