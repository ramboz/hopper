from world import world


def two_free():
    """Ada has 5 places on S001 and Bo 3. Two are free, but Cleo, who is first on the list, needs 5. Dan, who is second, needs 2."""
    w = world()
    w.book("S001", "Ada Holm", 5)
    w.book("S001", "Bo Lund", 3)
    w.book("S001", "Fay Dunn", 2)
    w.book("S001", "Cleo Strand", 5, 0, 0, None, "--wait")
    w.book("S001", "Dan Berg", 2, 0, 0, None, "--wait")
    w.ok("cancel", "B0003", now="04-02 11:00")
    return w


def load(w):
    return w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01")


def list_is(w, first, second):
    assert (w.status("W0001"), w.status("W0002")) == (first, second)


def test_b_others_can_book():
    """The sentences: if the first party on the list doesn't fit, others can book the free places, as usual at today's fare."""
    w = two_free()
    number = w.book("S001", "Eva Moor", 1)
    assert number == "B0004"
    assert w.cents(number) == [1250]
    assert "9/10 people" in load(w)


def test_b_others_can_move():
    """The sentences: or move to them."""
    w = two_free()
    number = w.book("S002", "Gil Rask", 2)
    w.ok("change", number, "S001")
    assert "10/10 people" in load(w)


def test_b_free_deck_too():
    """The sentences and the README: a party with a van that doesn't fit on the deck keeps nobody else from the seats, or from the deck that is free."""
    w = world()
    w.book("S001", "Ada Holm", 1, 0, 0, "van:24.5")
    w.book("S001", "Cleo Strand", 1, 0, 0, "van:6.0", "--wait")
    w.book("S001", "Eva Moor", 2)
    w.book("S001", "Finn Dahl", 1, 0, 0, "car:4.5")
    for part in ("4/10 people", "30.0/30.0 m", "1 waiting"):
        assert part in load(w)


def test_b_list_stays_in_order():
    """The last sentence: the list itself stays in order. Dan would fit and still doesn't get on before Cleo."""
    w = two_free()
    list_is(w, "waiting", "waiting")
    w.book("S001", "Eva Moor", 1)
    list_is(w, "waiting", "waiting")
    first, second = w.ok("wait", "list", "S001").splitlines()
    assert "Cleo Strand" in first
    assert "Dan Berg" in second


def test_b_first_party_gets_on_when_it_fits():
    """The last sentence and the README: when places come free, the first party gets them in the same command if all of it fits."""
    w = two_free()
    w.ok("cancel", "B0002")
    list_is(w, "promoted", "waiting")


def test_b_sold_places_are_gone_for_the_list():
    """The sentences: the places are booked as usual, so the first party has to wait until all of it fits beside those who booked."""
    w = two_free()
    number = w.book("S001", "Eva Moor", 1)
    w.ok("cancel", "B0002")
    list_is(w, "waiting", "waiting")
    w.ok("cancel", number)
    list_is(w, "promoted", "waiting")


def test_d_never_more_than_seats():
    """ADR-0007 and the README: there are never more people than seats. Only the free places can be booked."""
    w = two_free()
    w.refused(*w.booking("S001", "Eva Moor", 3))
    w.book("S001", "Eva Moor", 1)
    w.refused(*w.booking("S001", "Gil Rask", 2))


def test_d_waiting_party_keeps_its_fare():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined, a new booking that of today."""
    w = two_free()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("cancel", "B0002")
    assert w.cents(w.item("W0001")["booking"]) == [6250]
    assert w.cents(w.book("S002", "Eva Moor", 1)) == [1500]
