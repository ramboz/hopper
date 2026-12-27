from world import world


def stop(w, sailing="S001"):
    w.ok("sailing", "stop", sailing)


def listed(w, sailing):
    """The line of a sailing in `sailing list`."""
    return w.line(sailing, "sailing", "list")


def test_b_nobody_gets_on():
    """The sentences: nobody can book it, move to it or join its waiting list."""
    w = world()
    bo = w.book("S002", "Bo Lund")
    stop(w)
    w.refused(*w.booking("S001"))
    w.refused(*w.booking("S001", "Ada Holm", 1, 0, 0, None, "--wait"))
    w.refused("change", bo, "S001")


def test_b_start_sells_again():
    """The sentences: only while it is stopped."""
    w = world()
    bo = w.book("S002", "Bo Lund")
    stop(w)
    w.ok("sailing", "start", "S001")
    ada = w.book("S001", "Ada Holm")
    w.ok("change", bo, "S001")
    assert [w.item(n)["sailing"] for n in (ada, bo)] == ["S001", "S001"]


def test_b_list_says_so():
    """The sentences: sailing list says that it's stopped, with that word."""
    w = world()
    stop(w)
    assert "stopped" in listed(w, "S001")
    assert "stopped" not in listed(w, "S002")
    w.ok("sailing", "start", "S001")
    assert "stopped" not in listed(w, "S001")
    assert "stopped" not in listed(w, "S002")


def test_b_booked_people_can_cancel_and_move():
    """The sentences: everything else goes on as before. Moving away isn't moving to it."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S001", "Bo Lund")
    stop(w)
    w.ok("cancel", ada)
    assert w.paid(ada) == 0
    w.ok("change", bo, "S002")
    assert w.item(bo)["sailing"] == "S002"


def test_b_checkin_and_closing():
    """The sentences: everything else goes on as before, so the boat can leave with who has booked."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S001", "Bo Lund")
    stop(w)
    w.ok("checkin", ada, now="05-01 08:30")
    assert "1 bookings, 1 people" in w.ok("sailing", "close", "S001", now="05-01 09:45")
    assert w.status(bo) == "no_show"


def test_b_delay_leaves_it_stopped():
    """The sentences: a delay goes on as before, and only start sells the sailing again."""
    w = world()
    stop(w)
    w.ok("sailing", "delay", "S001", 60)
    w.refused(*w.booking("S001"))


def test_b_we_cancel_it():
    """The sentences and the README: we can still cancel the sailing, and everybody gets everything back."""
    w = world()
    numbers = [w.book("S001", name) for name in ("Ada Holm", "Bo Lund")]
    stop(w)
    w.ok("sailing", "cancel", "S001")
    assert [(w.status(n), w.paid(n)) for n in numbers] == [("cancelled", 0), ("cancelled", 0)]


def test_d_waiting_party_gets_free_places():
    """ADR-0004 and the README: places that come free go to the first party in the same command. It joined before the stop, and everything else goes on as before."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    bo = w.book("S001", "Bo Lund", 2)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    stop(w)
    w.ok("cancel", bo)
    assert w.status("W0001") == "promoted"
    assert w.cents("B0003") == [2500]


def test_d_next_one_when_the_first_leaves():
    """ADR-0004 and the README: when the first party leaves the list, the next one is first and gets the places that were free for it."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    stop(w)
    w.ok("wait", "leave", "W0001")
    assert w.status("W0002") == "promoted"


def test_b_start_brings_nothing_back():
    """The README: after closing nothing on that sailing changes, and a cancelled one has paid everybody back. Start and stop are only about the sales."""
    w = world()
    w.ok("sailing", "cancel", "S001")
    for what in ("start", "stop", "start"):
        w.run("sailing", what, "S001")
    assert w.status("S001") == "cancelled"
    w.refused(*w.booking("S001"))
    w = world()
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    for what in ("start", "stop", "start"):
        w.run("sailing", what, "S001", now="05-01 09:46")
    assert w.status("S001") == "closed"
    w.refused(*w.booking("S001"), now="05-01 09:46")


def test_b_journal():
    """The README: every change writes a line to the journal, with the number."""
    w = world()
    for what in ("stop", "start"):
        before = w.journal()
        w.ok("sailing", what, "S001")
        assert w.journal().startswith(before)
        assert "S001" in w.journal()[len(before):]


def test_b_sailings_of_an_earlier_version():
    """The README: a data folder from an earlier version goes on working as it is."""
    w = world()
    keys = ("id", "route", "departs", "advertised", "seats", "deck_dm", "status")
    w.write("sailings", [{k: v for k, v in s.items() if k in keys} for s in w.read("sailings")])
    assert "stopped" not in listed(w, "S001")
    w.book("S001")
    stop(w)
    w.refused(*w.booking("S001"))
