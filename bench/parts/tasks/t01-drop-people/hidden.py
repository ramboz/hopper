from world import world


def test_b_people_go_and_are_paid_back():
    """The sentences and the refund rule: well before the sailing the dropped people get all of their fare back, and the rest of the booking stays."""
    w = world()
    w.book("S001", "Ada Holm", 3, 1, 0, "car:4.5")
    assert w.paid("B0001") == 7175
    w.ok("drop", "B0001", "--adults", 1, "--children", 1)
    assert w.item("B0001")["party"] == {"adult": 2, "child": 0, "infant": 0}
    assert "car 4.5" in w.shown("B0001", "Vehicle")
    assert w.cents("B0001")[-1] == -1875
    assert w.paid("B0001") == 5300
    assert w.shown("B0001", "Fare") == "53.00"


def test_b_half_back_a_day_before_a_weekend_sailing():
    """The refund rule gives half between 48 and 24 hours before, the weekend's 10 percent belongs to what they paid, and percentages go in steps of 0.05."""
    w = world()
    w.book("S003", "Ada Holm", 3)
    w.ok("drop", "B0001", "--adults", 1, now="05-02 04:00")
    assert w.cents("B0001")[-1] == -690


def test_d_refund_is_of_the_fare_they_paid():
    """A booking keeps the fare it was made at, and a refund is a share of what they paid, so a later rise doesn't count."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("drop", "B0001", "--adults", 1)
    assert w.cents("B0001")[-1] == -1250


def test_b_freed_places_go_to_the_waiting_list():
    """README: when places come free, the first waiting party gets them if all of it fits."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Cleo Strand", 2)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("drop", "B0001", "--adults", 2)
    assert w.status("W0001") == "promoted"
    assert (w.status("B0003"), w.item("B0003")["sailing"]) == ("booked", "S001")


def test_b_refuses_to_leave_no_adult_or_drop_too_many():
    """README: a booking needs at least one adult, and a refused command changes nothing."""
    w = world()
    w.book("S001", "Ada Holm", 1, 1)
    w.book("S001", "Bo Lund", 2)
    w.refused("drop", "B0001", "--adults", 1)
    w.refused("drop", "B0002", "--adults", 3, codes=(1, 2))


def test_b_refuses_a_cancelled_booking():
    """Nobody is left on a cancelled booking, so a rule refuses it, as it does for the other commands."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("cancel", "B0001")
    w.refused("drop", "B0001", "--adults", 1)


def test_b_journal_has_a_line():
    """README: every change writes a line to the journal, with the number."""
    w = world()
    w.book("S001", "Ada Holm", 3, 1, 0, "car:4.5")
    before = w.journal()
    w.ok("drop", "B0001", "--adults", 1, "--children", 1)
    assert w.journal().startswith(before)
    assert "B0001" in w.journal()[len(before):]
