from world import world


def test_b_booking_is_back_and_paid():
    """The sentences: it is booked again, and what was refunded is paid in again."""
    w = world()
    b = w.book("S001", "Ada Holm", 2)
    w.ok("cancel", b, now="04-03 11:00")
    w.ok("restore", b, now="04-05 11:00")
    assert w.status(b) == "booked"
    assert w.paid(b) == 2500
    assert w.shown(b, "Fare", now="04-05 11:00") == "25.00"


def test_d_finished_day_stays_as_it_was():
    """ADR-0008 and the README: money counts on the day it moved, and the report of a finished day never changes."""
    w = world()
    b = w.book("S001", "Ada Holm", 2)
    w.ok("cancel", b, now="04-03 11:00")
    assert w.cash("04-03")["paid back"] == "-25.00"
    w.ok("restore", b, now="04-05 11:00")
    assert w.cash("04-03")["paid back"] == "-25.00"
    assert w.cash("04-05")["taken"] == "25.00"


def test_b_refused_when_the_place_is_gone():
    """The README: never more people than seats. The waiting party has the places by now."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    b = w.book("S001", "Cleo Strand", 2)
    waiting = w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("cancel", b)
    assert w.status(waiting) == "promoted"
    w.refused("restore", b)


def test_d_refused_while_somebody_waits():
    """ADR-0004: while anybody waits, nobody else gets on by any route, even if there are places."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    b = w.book("S001", "Cleo Strand", 2)
    waiting = w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.ok("cancel", b)
    assert w.status(waiting) == "waiting"
    w.refused("restore", b)


def test_b_refused_when_there_is_nothing_to_go_back_to():
    """The README: a cancelled sailing takes nobody, and nothing changes on a closed one. A booking that isn't cancelled can't be brought back."""
    w = world()
    b = w.book("S001")
    w.refused("restore", b)
    w.ok("sailing", "cancel", "S001")
    w.refused("restore", b)
    b = w.book("S002")
    w.ok("cancel", b)
    w.ok("sailing", "close", "S002")
    w.refused("restore", b)


def half_refunded():
    """12.50 paid, half of it refunded, and restored after the fare went up to 15.00."""
    w = world()
    b = w.book("S001")
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("cancel", b, now="04-30 04:00")
    assert w.cents(b) == [1250, -625]
    w.ok("restore", b, now="04-30 05:00")
    return w, b


def test_b_only_the_refund_is_paid_in_again():
    """The sentences: what we refunded is paid in again, here only half of the fare."""
    w, b = half_refunded()
    assert w.cents(b)[-1] == 625


def test_d_agreed_fare_stays():
    """ADR-0005: the booking keeps the fare of the day it was made."""
    w, b = half_refunded()
    assert w.paid(b) == 1250


def test_b_second_time_without_refund_costs_nothing():
    """The sentences: the second time nothing was refunded, so nothing is paid in."""
    w = world()
    b = w.book("S001")
    w.ok("cancel", b, now="04-03 11:00")
    w.ok("restore", b, now="04-05 11:00")
    w.ok("cancel", b, now="05-01 08:00")
    before = w.cents(b)
    w.ok("restore", b, now="05-01 08:05")
    assert w.status(b) == "booked"
    assert w.cents(b) == before
    assert w.paid(b) == 1250


def test_b_journal_has_a_line():
    """The README: every change writes a line with the number."""
    w = world()
    b = w.book("S001")
    w.ok("cancel", b)
    before = w.journal()
    w.ok("restore", b)
    assert w.journal().startswith(before)
    assert b in w.journal()[len(before):]
