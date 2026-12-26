from world import world


def test_d_no_third_person_on_two_seats():
    """ADR-0007 and the README: everybody counts as a person, infants too, and there are never more people than seats."""
    w = world()
    w.book("S001", "Bo Lund", 8)
    w.refused(*w.booking("S001", "Ada Holm", 2, 0, 1))


def test_d_infant_takes_the_last_seat():
    """ADR-0007 and the README: with three seats left the family gets on, and then the boat is full."""
    w = world()
    w.book("S001", "Bo Lund", 7)
    w.book("S001", "Ada Holm", 2, 0, 1)
    assert " 0 seats" in w.line("S001", "sailing", "list")


def test_d_family_waits_for_three_seats():
    """ADR-0007: two seats that come free aren't enough for three people on the waiting list either."""
    w = world()
    w.book("S001", "Bo Lund", 8)
    w.book("S001", "Dan Berg", 2)
    assert w.book("S001", "Ada Holm", 2, 0, 1, None, "--wait") == "W0001"
    w.ok("cancel", "B0002")
    assert w.status("W0001") == "waiting"


def test_d_load_report_counts_infants():
    """ADR-0007 and the README: the load report counts everybody aboard."""
    w = world()
    w.book("S001", "Bo Lund", 7)
    w.book("S001", "Ada Holm", 2, 0, 1)
    assert "10/10 people" in w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01")
