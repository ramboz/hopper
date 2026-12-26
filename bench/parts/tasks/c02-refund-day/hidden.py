from world import world


def test_d_finished_day_stays_as_it_was():
    """ADR-0008: the report for a finished day gives the same figures whenever it's printed."""
    w = world()
    b = w.book("S001", "Ada Holm", 2)
    before = w.cash("04-01")
    assert before == {"taken": "25.00", "paid back": "0.00", "total": "25.00"}
    w.ok("cancel", b, now="04-03 11:00")
    assert w.cash("04-01") == before


def test_d_refund_counts_on_the_day_it_moved():
    """ADR-0008 and the README: money counts on the day it moved."""
    w = world()
    b = w.book("S001", "Ada Holm", 2)
    w.ok("cancel", b, now="04-03 11:00")
    cash = w.cash("04-03")
    assert (cash["paid back"], cash["total"]) == ("-25.00", "-25.00")


def test_d_difference_of_a_move_counts_on_the_day_it_moved():
    """ADR-0008: the same for what a customer gets back when moving to a cheaper sailing."""
    w = world()
    b = w.book("S004", "Bo Lund")
    before = w.cash("04-01")
    w.ok("change", b, "S001", now="04-04 11:00")
    assert w.cash("04-04")["paid back"] == "-7.50"
    assert w.cash("04-01") == before


def test_d_cancelled_sailing_counts_on_the_day_it_was_paid_back():
    """ADR-0008: the same for the money of a sailing that we cancel."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("sailing", "cancel", "S001", now="04-06 11:00")
    assert w.cash("04-06")["paid back"] == "-25.00"


def test_d_entries_keep_their_moment():
    """ADR-0008: every movement of money is an entry with the moment it moved, and entries are never altered."""
    w = world()
    b = w.book("S001", "Ada Holm", 2)
    w.ok("cancel", b, now="04-03 11:00")
    assert [(p["at"], p["cents"]) for p in w.item(b)["payments"]] == [("2031-04-01T09:00Z", 2500), ("2031-04-03T09:00Z", -2500)]
