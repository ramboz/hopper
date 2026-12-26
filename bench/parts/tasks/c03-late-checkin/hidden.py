from world import world


def closed():
    """S001 with B0001 (2 people, checked in) and B0002 (1 person, who isn't there), closed at 09:35. Also gives what closing printed."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.book("S001", "Bo Lund", 1)
    w.ok("checkin", "B0001", now="05-01 09:00")
    return w, w.ok("sailing", "close", "S001", now="05-01 09:35")


def come_late(w):
    for time in ("09:38", "09:55"):
        w.run("checkin", "B0002", now=f"05-01 {time}")


def test_d_no_checkin_after_closing():
    """ADR-0009 and the README: who is aboard is settled at closing, also while check-in would still be open."""
    w, _ = closed()
    w.refused("checkin", "B0002", now="05-01 09:38")
    assert w.status("B0002") == "no_show"


def test_d_no_checkin_just_before_leaving():
    """ADR-0009 and the README: the same five minutes before the boat leaves."""
    w, _ = closed()
    w.refused("checkin", "B0002", now="05-01 09:55")


def test_d_manifest_stays_what_closing_printed():
    """ADR-0009: the list that the harbour watch holds is the list."""
    w, printed = closed()
    come_late(w)
    assert w.ok("manifest", "S001", now="05-01 09:56") == printed


def test_d_no_booking_after_closing():
    """ADR-0009 and the README: nobody is added after closing, by a booking either."""
    w = world()
    w.ok("sailing", "close", "S001", now="05-01 09:15")
    w.refused(*w.booking("S001", "Eva Moor"), now="05-01 09:20")


def test_d_load_report_keeps_the_number_aboard():
    """ADR-0009: the number aboard is settled at closing too."""
    w, _ = closed()
    come_late(w)
    assert "2/10 people" in w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now="05-01 12:00")
