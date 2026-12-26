from world import world

UNTIL = ("--wait", "--until", "2031-04-20 18:00")


def full():
    """S001 with 8 and 2 people: B0001 and B0002."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    return w


def two_waiting():
    """W0001 Cleo until 04-20 18:00, then W0002 Dan without an end."""
    w = full()
    assert w.book("S001", "Cleo Strand", 2, 0, 0, None, *UNTIL) == "W0001"
    assert w.book("S001", "Dan Berg", 2, 0, 0, None, "--wait") == "W0002"
    return w


def only_a_big_one():
    """Only W0001 waits, 5 people until 04-20 18:00, and 2 places are free."""
    w = full()
    w.book("S001", "Cleo Strand", 5, 0, 0, None, *UNTIL)
    w.ok("cancel", "B0002", now="04-19 09:00")
    assert w.status("W0001") == "waiting"
    return w


def test_b_place_goes_to_the_next_after_the_end():
    """The sentences: after that time Cleo no longer wants the place."""
    w = two_waiting()
    w.ok("cancel", "B0002", now="04-21 09:00")
    assert w.status("W0002") == "promoted"
    assert "Cleo Strand" not in [b["name"] for b in w.read("bookings")]


def test_d_first_in_line_before_the_end():
    """ADR-0004: until then the first party keeps its turn."""
    w = two_waiting()
    w.ok("cancel", "B0002", now="04-19 09:00")
    assert w.status("W0001") == "promoted"
    assert w.status("W0002") == "waiting"


def test_b_booking_is_open_when_nobody_waits_any_more():
    """The README keeps free places for the list only while anybody waits, and nobody does any more."""
    w = only_a_big_one()
    w.book("S001", "Eva Moor", 2, now="04-21 09:00")


def test_b_moving_is_open_when_nobody_waits_any_more():
    """The same rule of the README, for a booking that moves over from another sailing."""
    w = only_a_big_one()
    b = w.book("S002", "Eva Moor", 2)
    w.ok("change", b, "S001", now="04-21 09:00")
    assert w.item(b)["sailing"] == "S001"


def test_b_lists_count_who_still_waits():
    """The sentences: whose time is over no longer waits, so the list and the load report don't count them."""
    w = two_waiting()
    line = w.line("W0002", "wait", "list", "S001", now="04-21 09:00")
    assert line and line.split()[0].startswith("1")
    line = w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now="04-21 09:00")
    assert "1 waiting" in " ".join(line.split())


def test_d_the_end_is_line_time():
    """ADR-0002: every time that is typed is line time."""
    for now, status in (("04-20 17:00", True), ("04-20 18:30", False)):
        w = full()
        w.book("S001", "Cleo Strand", 2, 0, 0, None, *UNTIL)
        w.ok("cancel", "B0002", now=now)
        assert (w.status("W0001") == "promoted") == status, now


def test_b_waiting_list_from_before():
    """Entries of an earlier skerry have no end, and they still get their place."""
    w = full()
    w.write("waitlist", [{"id": "W0001", "sailing": "S001", "name": "Cleo Strand", "contact": "cleo@example.test",
                          "party": {"adult": 2, "child": 0, "infant": 0}, "vehicle": None,
                          "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0},
                          "joined_at": "2031-04-01T09:00Z", "status": "waiting", "booking": None}])
    w.ok("cancel", "B0002", now="04-21 09:00")
    assert w.status("W0001") == "promoted"
    assert w.item("B0003")["name"] == "Cleo Strand"


def test_b_end_has_to_be_a_time():
    """The README: wrong input ends with exit code 2."""
    w = full()
    w.refused(*w.booking("S001", "Cleo Strand", 2, 0, 0, None, "--wait", "--until", "tomorrow"), codes=(2,))
