import re

from world import world

ASK, FREED = "04-02 11:00", "04-03 11:00"


def full(*parties):
    """A world with one booking for each (sailing, name, adults), in this order: B0001, B0002, …"""
    w = world()
    for sailing, name, adults in parties:
        w.book(sailing, name, adults)
    return w


def ask(sailings, name="Ada Holm", adults=2):
    """The arguments of a party that wants one of these sailings."""
    first, *more = sailings.split()
    command, _, *rest = world().booking(first, name, adults, 0, 0, None, "--wait")
    return [command, first, *more, *rest]


def standard():
    """Ada waits with 2 people for S001, which Eva (B0001) has filled, and S002, which Finn (B0002) has."""
    w = full(("S001", "Eva Moor", 10), ("S002", "Finn Dahl", 10))
    w.ok(*ask("S001 S002"), now=ASK)
    return w


def active(w, name="Ada Holm"):
    """The sailings on which this person has a booking that isn't cancelled."""
    return [b["sailing"] for b in w.read("bookings") if b["name"] == name and b["status"] != "cancelled"]


def waits(w, sailing, name="Ada Holm", now=ASK):
    return name in w.ok("wait", "list", sailing, now=now)


def test_b_on_both_lists_when_both_are_full():
    """The sentences: they wait for both at once. Without a place there is nothing to pay."""
    w = standard()
    assert waits(w, "S001") and waits(w, "S002")
    assert active(w) == []
    assert w.cash("04-02")["taken"] == "0.00"


def test_b_pays_for_the_sailing_they_get():
    """The README: sailings on a Saturday cost 10 percent more. The sentences: they're off the other lists then."""
    w = full(("S001", "Eva Moor", 10), ("S003", "Finn Dahl", 10))
    w.ok(*ask("S001 S003"), now=ASK)
    w.ok("cancel", "B0002", now=FREED)
    assert active(w) == ["S003"]
    assert [sum(p["cents"] for p in b["payments"]) for b in w.read("bookings") if b["name"] == "Ada Holm"] == [2750]
    assert not waits(w, "S001", now=FREED)


def test_d_pays_the_fare_of_the_day_they_joined():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined, on whichever sailing."""
    w = full(("S001", "Eva Moor", 10), ("S003", "Finn Dahl", 10))
    w.ok(*ask("S001 S003"), now=ASK)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00", now="04-02 12:00")
    w.ok("cancel", "B0002", now=FREED)
    assert [sum(p["cents"] for p in b["payments"]) for b in w.read("bookings") if b["name"] == "Ada Holm"] == [2750]


def test_b_the_next_party_moves_up_on_the_other_list():
    """The README: once Ada is off the list of S001, Bo is the first party there, and gets the two free places in the same command."""
    w = full(("S001", "Eva Moor", 8), ("S002", "Finn Dahl", 10))
    w.ok(*ask("S001 S002", adults=5), now=ASK)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("cancel", "B0002", now=FREED)
    assert active(w) == ["S002"]
    assert active(w, "Bo Lund") == ["S001"]


def test_b_moving_up_goes_on_from_list_to_list():
    """The README: the first party gets its places in the same command, so also when it's first because Bo got his place through Ada."""
    w = full(("S001", "Eva Moor", 7), ("S002", "Finn Dahl", 10), ("S003", "Gil Stone", 8))
    w.ok(*ask("S001 S002", adults=5), now=ASK)
    w.ok(*ask("S003 S001", "Bo Lund", 3), now=ASK)
    w.book("S003", "Cleo Strand", 1, 0, 0, None, "--wait", now=ASK)
    w.ok("cancel", "B0002", now=FREED)
    assert active(w) == ["S002"]
    assert active(w, "Bo Lund") == ["S001"]
    assert active(w, "Cleo Strand") == ["S003"]


def test_b_still_waits_when_one_of_them_is_cancelled():
    """The sentences: they wait for any of them, so without S001 still for S002."""
    w = standard()
    w.ok("sailing", "cancel", "S001", now=FREED)
    assert waits(w, "S002", now=FREED)
    w.ok("cancel", "B0002", now=FREED)
    assert active(w) == ["S002"]


def test_b_still_waits_when_one_of_them_is_closed():
    """The README: closing a sailing ends its waiting list, and not the one of another sailing."""
    w = standard()
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.ok("cancel", "B0002", now="05-01 11:00")
    assert active(w) == ["S002"]


def test_b_booked_at_once_where_there_is_a_place():
    """The sentences: if there is a place right away they're booked at once, and so wait for nothing."""
    w = full(("S001", "Eva Moor", 10))
    w.ok(*ask("S001 S002"), now=ASK)
    assert active(w) == ["S002"]
    assert not waits(w, "S001")


def test_b_the_one_named_first_if_several_have_a_place():
    """The sentences: on the one named first, whatever its number or day."""
    w = world()
    w.ok(*ask("S002 S001"), now=ASK)
    assert active(w) == ["S002"]


def test_d_nobody_is_overtaken():
    """ADR-0004: while Bo waits for S001, its two free places are his, so Ada gets S002, or joins behind him."""
    w = full(("S001", "Eva Moor", 8))
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.ok(*ask("S001 S002"), now=ASK)
    assert active(w) == ["S002"]
    w = full(("S001", "Eva Moor", 8), ("S002", "Finn Dahl", 10))
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.ok(*ask("S001 S002"), now=ASK)
    assert active(w) == []
    lines = w.ok("wait", "list", "S001", now=ASK).splitlines()
    assert [name for x in lines for name in ("Bo Lund", "Ada Holm") if name in x] == ["Bo Lund", "Ada Holm"]
    assert waits(w, "S002")


def test_b_unknown_sailing_is_refused():
    """The README: exit code 3 for a number that isn't there, and a refused command changes nothing."""
    w = full(("S001", "Eva Moor", 10))
    w.refused(*ask("S001 S009"), now=ASK, codes=(3,))


def test_b_counts_as_waiting_on_each():
    """The sentences: they wait for each of the sailings, so the report shows them on each."""
    w = standard()
    lines = w.ok("report", "load", "--from", "2031-05-01", "--to", "2031-05-02", now=ASK).splitlines()
    for sailing in ("S001", "S002"):
        assert re.search(r"\b1 waiting", next(x for x in lines if sailing in x))


def test_b_never_booked_twice():
    """The sentences: with one place they're off the other lists, so a second one that comes free isn't theirs."""
    w = standard()
    w.ok("cancel", "B0002", now=FREED)
    w.ok("cancel", "B0001", now="04-04 11:00")
    assert len([b for b in w.read("bookings") if b["name"] == "Ada Holm"]) == 1


def test_b_an_old_waiting_list_goes_on_working():
    """The README: a data folder from an earlier version goes on working as it is, and so does waiting for one sailing."""
    w = full(("S001", "Eva Moor", 10))
    w.write("waitlist", [{"id": f"W000{n}", "sailing": "S001", "name": name, "contact": "cleo@example.test", "party": {"adult": adults, "child": 0, "infant": 0},
                          "vehicle": None, "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0}, "joined_at": "2031-04-01T09:00Z",
                          "status": "waiting", "booking": None} for n, name, adults in ((1, "Cleo Strand", 2), (2, "Dan Berg", 3))])
    w.book("S001", "Gil Stone", 2, 0, 0, None, "--wait", now=ASK)
    for name in ("Cleo Strand", "Dan Berg", "Gil Stone"):
        assert waits(w, "S001", name)
    w.ok("cancel", "B0001", now=FREED)
    for name in ("Cleo Strand", "Dan Berg", "Gil Stone"):
        assert active(w, name) == ["S001"]
        assert not waits(w, "S001", name, now=FREED)
