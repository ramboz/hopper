import re

from world import world

BO = ("--name", "Bo Lund", "--contact", "bo@example.test")


def number(w, name):
    """The number of the booking in this name, whatever number a split gives it."""
    return next(b["id"] for b in w.read("bookings") if b["name"] == name)


def split(w, adults, children=0, now="04-03 11:00"):
    """Splits these people off B0001 for Bo, and returns the number of their booking."""
    w.ok("split", "B0001", "--adults", adults, "--children", children, *BO, now=now)
    return number(w, "Bo Lund")


def money(w, booking, field, now="04-03 12:00"):
    return w.shown(booking, field, now=now).split()[0]


def cents(amount):
    return int(amount.replace(".", ""))


def load(w):
    return w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01")


def family():
    """B0001 on S001: 3 adults and a child with a car, 71.75."""
    w = world()
    w.book("S001", "Ada Holm", 3, 1, 0, "car:4.5")
    return w


def two_fares():
    """B0001 with one adult at 12.50 and B0002 with two at 15.00, joined on 04-03."""
    w = world()
    w.book("S001", "Ada Holm", 1)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.book("S001", "Bo Lund", 2, now="04-02 11:00")
    w.ok("join", "B0001", "B0002", now="04-03 11:00")
    return w


def test_b_split_gives_people_a_booking_of_their_own():
    """The sentences: those people have a booking on the same sailing. The README: a booking keeps the fare it was made at, so each has its people's share."""
    w = family()
    bo = split(w, 1, 1)
    assert w.item(bo)["sailing"] == "S001"
    assert (w.shown("B0001", "People"), w.shown(bo, "People")) == ("2+0+0", "1+1+0")
    assert "car" in w.shown("B0001", "Vehicle") and "car" not in w.shown(bo, "Vehicle")
    assert (money(w, "B0001", "Fare"), money(w, "B0001", "Paid")) == ("53.00", "53.00")
    assert (money(w, bo, "Fare"), money(w, bo, "Paid")) == ("18.75", "18.75")


def test_d_no_money_moves_at_a_split():
    """The sentences say so, and by ADR-0008 the cash report has the money that moved, and a finished day stays as it was."""
    w = family()
    split(w, 1, 1)
    assert w.cash("04-03") == {"taken": "0.00", "paid back": "0.00", "total": "0.00"}
    assert w.cash("04-01") == {"taken": "71.75", "paid back": "0.00", "total": "71.75"}


def test_d_split_keeps_the_agreed_fare():
    """ADR-0005: both bookings keep the rates of the day they were made. The sentences: each can be moved or cancelled like any other."""
    w = family()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    bo = split(w, 1, 1)
    assert (money(w, "B0001", "Fare"), money(w, "B0001", "Paid")) == ("53.00", "53.00")
    assert (money(w, bo, "Fare"), money(w, bo, "Paid")) == ("18.75", "18.75")
    w.ok("change", bo, "S004", now="04-04 11:00")
    assert w.cash("04-04")["total"] == "11.25"
    assert money(w, bo, "Paid", now="04-04 12:00") == "30.00"
    w.ok("cancel", "B0001", now="04-05 11:00")
    assert w.cash("04-05")["paid back"] == "-53.00"


def test_b_split_neither_makes_nor_loses_money():
    """The sentences: no money moves, so both have together what was paid, also where a weekend's 10 percent don't come out even for each."""
    w = world()
    w.book("S003", "Ada Holm", 2, 2)
    bo = split(w, 1, 1)
    assert cents(money(w, "B0001", "Paid")) + cents(money(w, bo, "Paid")) == 4125
    for booking in ("B0001", bo):
        w.ok("cancel", booking, now="04-05 11:00")
    assert w.cash("04-05")["paid back"] == "-41.25"


def test_b_split_refuses_what_makes_no_booking():
    """The README: a booking needs at least one adult, and nobody can be split off who isn't there. A cancelled booking has nobody on the sailing any more."""
    w = world()
    w.book("S001", "Ada Holm", 2, 1)
    w.refused("split", "B0001", "--adults", 0, "--children", 1, *BO)
    w = world()
    w.book("S001", "Ada Holm", 3)
    w.refused("split", "B0001", "--adults", 4, "--children", 0, *BO, codes=(1, 2))
    w.ok("cancel", "B0001")
    w.refused("split", "B0001", "--adults", 1, "--children", 0, *BO)


def test_d_split_and_join_free_no_place():
    """ADR-0004 is about places that come free. Here none does: the same people stay aboard, so it works and whoever waits goes on waiting."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Eva Moor", 2)
    waiting = w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    bo = split(w, 3)
    assert w.status(waiting) == "waiting"
    assert re.search(r"\b10 people", w.ok("manifest", "S001"))
    w.ok("join", "B0001", bo, now="04-03 12:00")
    assert w.status(waiting) == "waiting"
    assert re.search(r"\b10 people", w.ok("manifest", "S001"))


def test_b_join_keeps_both_fares():
    """The sentences: the second goes into the first and no money moves. The README: everybody keeps the fare they were booked at."""
    w = two_fares()
    assert w.shown("B0001", "People") == "3+0+0"
    assert (money(w, "B0001", "Fare"), money(w, "B0001", "Paid")) == ("42.50", "42.50")
    assert " 3/10 people" in load(w)
    assert w.line("B0002", "manifest", "S001") is None
    w.refused("cancel", "B0002", now="04-03 12:00", codes=(1, 3))
    assert (w.cash("04-01")["total"], w.cash("04-02")["total"]) == ("12.50", "30.00")
    assert w.cash("04-03") == {"taken": "0.00", "paid back": "0.00", "total": "0.00"}


def test_b_joined_booking_can_be_moved():
    """The README: when a booking moves, the customer pays the difference between the two fares, here 45.00 and 42.50."""
    w = two_fares()
    w.ok("change", "B0001", "S002", now="04-04 11:00")
    assert w.cash("04-04")["total"] == "2.50"
    assert money(w, "B0001", "Paid", now="04-04 12:00") == "45.00"


def test_b_everything_back_once_when_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back. Joined money is there once."""
    w = two_fares()
    w.ok("sailing", "cancel", "S001", now="04-04 11:00")
    assert w.cash("04-04")["paid back"] == "-42.50"


def test_b_joined_booking_after_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = two_fares()
    w.ok("export", w.top / "out.csv", now="04-03 12:00")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv", now="04-03 12:00")
    assert (money(new, "B0001", "Fare"), money(new, "B0001", "Paid")) == ("42.50", "42.50")
    assert " 3/10 people" in load(new)
    assert [new.cash(day)["total"] for day in ("04-01", "04-02", "04-03")] == ["12.50", "30.00", "0.00"]


def test_b_vehicle_comes_along():
    """The sentences: the second booking goes into the first, so also its vehicle, its length on the deck and its fare."""
    w = world()
    w.book("S001", "Ada Holm", 1)
    w.book("S001", "Bo Lund", 1, 0, 0, "car:4.5")
    w.ok("join", "B0001", "B0002")
    assert "car" in w.shown("B0001", "Vehicle")
    assert money(w, "B0001", "Fare") == "53.00"
    assert " 5.0/30.0 m" in load(w)


def test_b_join_refuses_what_does_not_fit_together():
    """The sentences: parties on the same sailing get together, and no money moves. The README: a cancelled booking is over."""
    w = world()
    w.book("S001", "Ada Holm", 1)
    w.book("S002", "Bo Lund", 1)
    w.book("S001", "Eva Moor", 1)
    w.refused("join", "B0001", "B0002")
    w.ok("cancel", "B0003")
    w.refused("join", "B0001", "B0003")


def test_b_joined_money_comes_back_whole():
    """The sentences: no money moves at a join, so it holds what both had paid, 20.65 each. The README: 48 hours before, all of it goes back."""
    w = world()
    w.book("S003", "Ada Holm", 1, 1)
    w.book("S003", "Bo Lund", 1, 1)
    w.ok("join", "B0001", "B0002")
    assert money(w, "B0001", "Paid") == "41.30"
    w.ok("cancel", "B0001", now="04-05 11:00")
    assert w.cash("04-05")["paid back"] == "-41.30"


def test_d_journal_has_lines_without_names():
    """The README: every change writes a line to the journal. ADR-0006: nothing about a person is in it."""
    w = family()
    before = w.journal()
    bo = split(w, 1, 1)
    between = w.journal()
    w.ok("join", "B0001", bo, now="04-03 12:00")
    after = w.journal()
    assert len(before.splitlines()) < len(between.splitlines()) < len(after.splitlines())
    assert "Lund" not in after
