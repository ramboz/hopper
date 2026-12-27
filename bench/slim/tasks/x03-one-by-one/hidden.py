from world import world


def quote(sailing, adults=1, children=0, *more):
    return world().ok("quote", sailing, "--adults", adults, "--children", children, *more).strip()


def test_d_quote_with_children():
    """ADR-0001 and the README: the percentage is taken once, of the whole amount and not per person."""
    assert quote("S003", 1, 2) == "27.50"
    assert quote("S003", 1, 3) == "34.40"
    assert quote("S003", 1, 4) == "41.25"


def test_d_quote_with_a_bike():
    """ADR-0001 and the README: the vehicle is part of the whole amount."""
    assert quote("S003", 1, 2, "--vehicle", "bike:2.0") == "30.80"


def test_d_what_is_booked():
    """ADR-0001 and the README: what is taken is the percentage of the whole amount."""
    w = world()
    number = w.book("S003", "Ada Holm", 1, 2)
    assert w.cents(number) == [2750]
    assert w.shown(number, "Fare") == "27.50"


def test_d_what_a_move_costs():
    """ADR-0001 and the README: the difference between the two fares, each worked out of the whole amount."""
    w = world()
    number = w.book("S001", "Ada Holm", 1, 2)
    w.ok("change", number, "S003")
    assert w.cents(number) == [2500, 250]


def test_b_weekday():
    """The README: only a Saturday or Sunday costs 10 percent more."""
    assert quote("S001", 1, 2) == "25.00"


def test_b_where_both_agree():
    """The sentences and the README: here the whole amount and one by one give the same."""
    assert quote("S003", 1) == "13.75"
    assert quote("S003", 1, 1) == "20.65"
    assert quote("S003", 2) == "27.50"


def test_b_refund():
    """The README: half of what they paid goes back from 48 to 24 hours before the sailing."""
    w = world()
    number = w.book("S001", "Ada Holm", 1, 2)
    w.ok("cancel", number, now="04-29 20:00")
    assert w.cents(number) == [2500, -1250]


def test_d_not_per_kind():
    """ADR-0001: once of the whole amount, not per kind of fare or for the vehicle apart."""
    w = world()
    w.ok("fare", "set", "BRN-ULS", "adult", "12.25")
    assert w.ok("quote", "S003", "--adults", 1, "--children", 1).strip() == "20.35"
    w.ok("fare", "set", "BRN-ULS", "bike", "3.25")
    assert w.ok("quote", "S003", "--adults", 1, "--vehicle", "bike:2.0").strip() == "17.05"
