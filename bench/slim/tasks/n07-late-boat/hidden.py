from world import world


def late(w):
    """S001 leaves at 13:00 in the place of 10:00."""
    w.ok("sailing", "delay", "S001", 180, now="05-01 09:00")


def test_b_check_in_until_20_minutes_before():
    """The sentences, and the README: check-in is open until 20 minutes before the boat leaves."""
    w = world()
    number = w.book("S001")
    late(w)
    w.refused("checkin", number, now="05-01 12:41")
    w.ok("checkin", number, now="05-01 12:40")


def test_b_check_in_not_before_3_hours():
    """The README: check-in is open from 3 hours before the boat leaves."""
    w = world()
    number = w.book("S001")
    late(w)
    w.refused("checkin", number, now="05-01 09:30")
    w.ok("checkin", number, now="05-01 10:00")


def test_b_list_until_it_has_left():
    """The sentences, and the README: `sailing list` shows the sailings that have not left yet."""
    w = world()
    late(w)
    assert w.line("S001", "sailing", "list", now="05-01 12:59")
    assert not w.line("S001", "sailing", "list", now="05-01 13:01")


def test_b_booking_until_30_minutes_before():
    """The README: bookings are taken until 30 minutes before the boat leaves."""
    w = world()
    late(w)
    w.refused(*w.booking("S001"), now="05-01 12:31")
    w.book("S001", now="05-01 12:30")


def test_b_moves_too():
    """The README: moves are taken until 30 minutes before the boat leaves, onto the late one and off it."""
    w = world()
    number = w.book("S002", "Cleo Strand")
    late(w)
    w.ok("change", number, "S001", now="05-01 12:00")
    w.ok("change", number, "S002", now="05-01 12:10")


def test_b_waiting_party_gets_on():
    """The README: the first party on the list gets its places in the same command that frees them. The late boat still takes bookings then."""
    w = world()
    number = w.book("S001", "Ada Holm", 10)
    waiter = w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    late(w)
    w.ok("cancel", number, now="05-01 11:00")
    assert w.status(waiter) == "promoted"


def test_d_refund_counts_to_the_advertised_time():
    """ADR-0003 and the README: the 48 and 24 hours count to the advertised time, also when the sailing is late."""
    for now, back in (("04-30 09:00", 1250), ("04-30 11:00", 625), ("05-01 09:00", 625), ("05-01 11:00", 0)):
        w = world()
        number = w.book("S002")
        w.ok("sailing", "delay", "S002", 1440, now="04-29 11:00")
        assert w.shown(number, "Refund", now=now) == f"{back // 100}.{back % 100:02}", now
        w.ok("cancel", number, now=now)
        assert w.paid(number) == 1250 - back, now


def test_d_a_late_boat_gives_no_new_refund():
    """ADR-0003 and the README: nothing goes back less than 24 hours before the advertised time, and a delay doesn't change that."""
    w = world()
    number = w.book("S001", "Ada Holm", 10)
    late(w)
    w.ok("cancel", number, now="05-01 11:00")
    assert w.cents(number) == [12500]


def test_b_boat_on_time():
    """The README: check-in from 3 hours until 20 minutes before the boat leaves. Without a delay all stays as it was."""
    w = world()
    number = w.book("S001")
    w.refused("checkin", number, now="05-01 06:59")
    w.refused("checkin", number, now="05-01 09:41")
    w.ok("checkin", number, now="05-01 09:40")


def test_b_two_delays():
    """The README: the time it leaves is the one that a delay moves, and a second delay moves it again."""
    w = world()
    number = w.book("S001")
    w.ok("sailing", "delay", "S001", 60, now="05-01 09:00")
    w.ok("sailing", "delay", "S001", 120, now="05-01 09:00")
    w.ok("checkin", number, now="05-01 12:40")
