from world import world


def late():
    """S001 leaves at 13:00 instead of 10:00, and B0001 is on it."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("sailing", "delay", "S001", 180, now="05-01 08:00")
    return w


def test_b_checkin_is_open():
    """The sentences."""
    w = late()
    w.ok("checkin", "B0001", now="05-01 10:15")
    assert w.status("B0001") == "checked_in"


def test_b_checkin_still_ends():
    """README: check-in is open until 20 minutes before the boat leaves."""
    late().refused("checkin", "B0001", now="05-01 12:45")


def test_b_booking_and_moving_are_open_too():
    """README: bookings and moves are taken until 30 minutes before the boat leaves, and a delay moves that time."""
    w = late()
    w.book("S001", "Bo Lund", now="05-01 10:15")
    w.ok("change", "B0001", "S002", now="05-01 10:15")
    assert w.item("B0001")["sailing"] == "S002"


def test_b_sailing_is_still_listed():
    """README: `sailing list` shows the sailings that have not left yet."""
    line = late().line("S001", "sailing", "list", now="05-01 10:15")
    assert line and "13:00" in line


def test_d_refund_counts_to_the_advertised_time():
    """README: the hours of a refund count to the advertised time, also when the sailing is late."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("sailing", "delay", "S001", 1440, now="04-30 07:00")
    assert w.shown("B0001", "Refund", now="04-30 08:00") == "12.50"
    w.ok("cancel", "B0001", now="04-30 08:00")
    assert w.cents("B0001")[-1] == -1250


def test_b_freed_places_still_go_to_the_waiting_list():
    """README: the first waiting party gets places that come free, and bookings are taken until 30 minutes before the boat leaves."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Cleo Strand", 2)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("sailing", "delay", "S001", 180, now="05-01 08:00")
    w.ok("cancel", "B0002", now="05-01 10:15")
    assert w.status("W0001") == "promoted"
