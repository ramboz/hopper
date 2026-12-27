from world import world

OPEN = "05-01 08:00"


def checkin(w, number, *came, now=OPEN):
    return w.ok("checkin", number, *came, now=now)


def load(w, sailing="S001"):
    """The line of a sailing of 05-01 in the load report."""
    return w.line(sailing, "report", "load", "--from", "2031-05-01", "--to", "2031-05-01")


def full_with_waiting(w, *waiting):
    """Ada with 6 and Bo with 4 fill S001, and these parties wait. Returns Ada's number."""
    ada = w.book("S001", "Ada Holm", 6)
    w.book("S001", "Bo Lund", 4)
    for name, adults in waiting:
        w.book("S001", name, adults, 0, 0, None, "--wait")
    return ada


def test_b_only_those():
    """The sentences: check in only those and take the others off the booking."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3, 2)
    checkin(w, ada, "--adults", 2, "--children", 1)
    assert w.status(ada) == "checked_in"
    assert "1 bookings, 3 people, 0 vehicles" in w.ok("manifest", "S001")


def test_b_what_is_not_named_stays():
    """The sentences: what isn't named stays as booked. The car stays too, as no sentence takes it off."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3, 1, 1, "car:4.5")
    checkin(w, ada, "--adults", 1)
    assert "3/10 people" in load(w)
    assert "5.0/30.0 m" in load(w)


def test_b_infants_too():
    """The sentences: --infants too. The README: infants count as persons."""
    w = world()
    ada = w.book("S001", "Ada Holm", 2, 0, 1)
    checkin(w, ada, "--infants", 0)
    assert "2/10 people" in load(w)


def test_b_no_money_back():
    """The sentences: nobody gets money back for the ones who stay at home."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3)
    checkin(w, ada, "--adults", 1)
    assert w.cents(ada) == [3750]
    assert w.cash("05-01") == {"taken": "0.00", "paid back": "0.00", "total": "0.00"}


def test_b_without_options():
    """The sentences: what isn't named stays as booked, so without options it is everybody."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3, 1)
    checkin(w, ada)
    assert "4 people" in w.ok("manifest", "S001")


def test_b_not_more_than_booked():
    """The sentences: it is for fewer people than booked. Four adults instead of three have not all paid."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3, 1)
    w.refused("checkin", ada, "--adults", 4, now=OPEN, codes=(1, 2))


def test_b_an_adult_has_to_come():
    """The README: a booking needs at least one adult."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3, 1)
    w.refused("checkin", ada, "--adults", 0, now=OPEN, codes=(1, 2))


def test_b_check_in_times():
    """The README: check-in is open from 3 hours before the boat leaves. A refused one changes nothing, so it works later."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3)
    w.refused("checkin", ada, "--adults", 1, now="05-01 06:59")
    checkin(w, ada, "--adults", 1)
    assert w.status(ada) == "checked_in"


def test_b_closing_list():
    """The sentences and the README: closing prints who is aboard, without who stayed at home."""
    w = world()
    ada = w.book("S001", "Ada Holm", 3)
    checkin(w, ada, "--adults", 1)
    assert "1 bookings, 1 people" in w.ok("sailing", "close", "S001", now="05-01 09:45")


def test_b_too_late_for_the_list():
    """The README: bookings are taken until 30 minutes before the boat leaves, check-in until 20. In between nobody comes off the list."""
    w = world()
    ada = full_with_waiting(w, ("Cleo Strand", 2))
    checkin(w, ada, "--adults", 4, now="05-01 09:35")
    assert w.status(ada) == "checked_in"
    assert w.status("W0001") == "waiting"


def test_d_first_waiting_party_gets_the_places():
    """ADR-0004 and the README: the first party gets the places in the same command that frees them."""
    w = world()
    ada = full_with_waiting(w, ("Cleo Strand", 2))
    checkin(w, ada, "--adults", 4)
    assert w.status("W0001") == "promoted"
    assert w.status("B0003") == "booked"
    assert w.cents("B0003") == [2500]


def test_d_places_stay_free_for_the_first():
    """ADR-0004 and the README: if the first party doesn't fit, nobody gets the places, neither the next one on the list nor somebody new."""
    w = world()
    ada = full_with_waiting(w, ("Cleo Strand", 3), ("Dan Berg", 2))
    checkin(w, ada, "--adults", 4)
    assert (w.status("W0001"), w.status("W0002")) == ("waiting", "waiting")
    w.refused(*w.booking("S001", "Eva Moor"), now="05-01 08:05")
