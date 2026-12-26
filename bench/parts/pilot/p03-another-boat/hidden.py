from world import world


def test_b_either_one_can_be_left_out():
    """The sentences: what is given changes, what is left out stays."""
    w = world()
    w.ok("sailing", "resize", "S001", "--seats", 13)
    assert (w.item("S001")["seats"], w.item("S001")["deck_dm"]) == (13, 300)
    w.ok("sailing", "resize", "S001", "--deck", "35.5")
    assert (w.item("S001")["seats"], w.item("S001")["deck_dm"]) == (13, 355)


def test_b_new_places_go_to_the_waiting_list():
    """The README: when places come free, the first party on the list gets them."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    waiting = w.book("S001", "Cleo Strand", 3, 0, 0, None, "--wait")
    w.ok("sailing", "resize", "S001", "--seats", 13)
    assert w.status(waiting) == "promoted"


def test_b_never_fewer_seats_than_people():
    """The README: there are never more people than seats."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    w.refused("sailing", "resize", "S001", "--seats", 9)


def test_b_deck_that_is_just_long_enough():
    """The README: a vehicle takes its own length plus 0.5 m, so 5 m is enough for a car of 4.5 m."""
    w = world()
    w.book("S001", "Ada Holm", 1, 0, 0, "car:4.5")
    w.ok("sailing", "resize", "S001", "--deck", "5")
    assert w.item("S001")["deck_dm"] == 50


def test_d_deck_keeps_the_gap():
    """ADR-0012: every vehicle takes its length plus 0.5 m, the last one too, so 4.8 m is too short for a car of 4.5 m."""
    w = world()
    w.book("S001", "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused("sailing", "resize", "S001", "--deck", "4.8")


def test_d_closed_sailing_stays_as_it_is():
    """ADR-0009 and the README: after closing, nothing on that sailing changes."""
    w = world()
    w.ok("sailing", "close", "S001")
    w.refused("sailing", "resize", "S001", "--seats", 13)


def test_b_journal_has_a_line():
    """The README: every change writes a line with the number."""
    w = world()
    before = w.journal()
    w.ok("sailing", "resize", "S001", "--seats", 13)
    assert w.journal().startswith(before)
    assert "S001" in w.journal()[len(before):]
