from world import world


def too_big():
    """S001 is full with 5, 3 and 2 people. W0001 waits with 5 and W0002 with 2, and then 2 places come free."""
    w = world()
    for name, adults in (("Ada Holm", 5), ("Bo Lund", 3), ("Fay Lind", 2)):
        w.book("S001", name, adults)
    w.book("S001", "Cleo Strand", 5, 0, 0, None, "--wait")
    w.book("S001", "Dan Berg", 2, 0, 0, None, "--wait")
    w.ok("cancel", "B0003")
    return w


def test_d_places_stay_free_for_the_first():
    """ADR-0004: if the first party doesn't fit, the places stay free for it."""
    w = too_big()
    assert [x["status"] for x in w.read("waitlist")] == ["waiting", "waiting"]
    assert len(w.read("bookings")) == 3


def test_d_nobody_books_past_the_list():
    """ADR-0004: while anybody waits, nobody else gets on."""
    w = too_big()
    w.refused(*w.booking("S001", "Eva Moor", 1))


def test_d_first_party_gets_on_when_all_of_it_fits():
    """ADR-0004: with three more places free, the family of five is next."""
    w = too_big()
    w.ok("cancel", "B0002")
    assert w.status("W0001") == "promoted"
    assert sum(w.item(w.item("W0001")["booking"])["party"].values()) == 5
    assert w.status("W0002") == "waiting"


def test_d_next_party_when_the_first_leaves():
    """ADR-0004: the second party is first once the one before it has left the list."""
    w = too_big()
    w.ok("wait", "leave", "W0001")
    assert w.status("W0002") == "promoted"
