import re

from world import world

LATE = "04-02 12:00"  # 25 hours after the hold was made


def held():
    """B0001, 2 adults on S001, held on 04-01 at 11:00."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--hold")
    return w


def load(w, now):
    return w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now=now)


def test_b_hold_keeps_places_without_money():
    """The sentences: it keeps the places, and nothing is paid."""
    w = held()
    assert w.cash("04-01")["taken"] == "0.00"
    assert " 8 seats" in w.line("S001", "sailing", "list")


def test_d_pays_the_fare_of_the_day_it_was_held():
    """ADR-0005 and the README: a booking keeps the fare it was made at, and money counts on the day it moved."""
    w = held()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("pay", "B0001", now="04-02 10:00")
    assert w.paid("B0001") == 2500
    assert w.cash("04-02")["taken"] == "25.00"


def test_b_no_paying_after_the_time():
    """The sentences: after 24 hours the places are free again, so there is nothing left to pay for."""
    held().refused("pay", "B0001", now=LATE)


def test_b_places_are_free_after_the_time():
    """The sentences: the places are free again, wherever places are counted, also before anybody changes something."""
    w = held()
    assert re.search(r"\b0 people", w.ok("manifest", "S001", now=LATE))
    assert " 0/10 people" in load(w, LATE)
    w.book("S001", "Bo Lund", 10, now=LATE)
    assert re.search(r"\b10 people", w.ok("manifest", "S001", now=LATE))
    assert " 10/10 people" in load(w, LATE)


def test_b_nothing_paid_back_for_a_hold():
    """The README: a refund is a part of what was paid, and every entry is money that moved. Nothing was paid here."""
    for command in (("cancel", "B0001"), ("sailing", "cancel", "S001")):
        w = held()
        w.ok(*command, now="04-01 15:00")
        assert w.cents("B0001") == []


def test_b_hold_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so also a hold and its end."""
    w = held()
    w.ok("export", w.top / "out.csv", now="04-01 13:00")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv", now="04-01 13:00")
    assert new.paid("B0001") == 0
    new.book("S001", "Bo Lund", 10, now=LATE)


def test_d_freed_places_belong_to_the_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list."""
    w = world()
    w.book("S001", "Bo Lund", 8)
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--hold")
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.refused(*w.booking("S001", "Eva Moor"), now=LATE)
