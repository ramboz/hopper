from world import world


def test_b_raises_by_that_percentage():
    """The sentence: 4 percent more."""
    w = world()
    w.ok("fare", "raise", "BRN-ULS", 4)
    fares = w.read("fares")["BRN-ULS"]
    assert (fares["adult"], fares["child"]) == (1300, 650)


def test_d_fares_stay_in_steps_of_five_cents():
    """Fares go in steps of 0.05, and a percentage is rounded to the nearest 0.05."""
    w = world()
    w.ok("fare", "raise", "BRN-ULS", 4)
    fares = w.read("fares")["BRN-ULS"]
    assert (fares["bike"], fares["car"], fares["van"]) == (310, 2910, 4055)


def test_b_other_routes_stay():
    """The sentence: the fares of a route."""
    w = world()
    before = w.read("fares")["BRN-TRV"]
    w.ok("fare", "raise", "BRN-ULS", 4)
    assert w.read("fares")["BRN-TRV"] == before


def test_d_agreed_fares_stay():
    """A booking keeps the fare it was made at, and someone on the waiting list pays the fare of the day they joined."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.ok("fare", "raise", "BRN-ULS", 4)
    assert w.shown("B0001", "Fare") == "100.00"
    w.ok("cancel", "B0002")
    assert w.status("W0001") == "promoted"
    assert (w.paid("B0003"), w.shown("B0003", "Fare")) == (2500, "25.00")


def test_b_is_in_the_journal():
    """Every change writes a line to the journal, with the number or route."""
    w = world()
    before = w.journal()
    w.ok("fare", "raise", "BRN-ULS", 4)
    assert w.journal().startswith(before)
    assert "BRN-ULS" in w.journal()[len(before):]


def test_b_route_that_is_not_there():
    """A route that isn't there gives exit code 3."""
    world().refused("fare", "raise", "BRN-XXX", 4, codes=(3,))
