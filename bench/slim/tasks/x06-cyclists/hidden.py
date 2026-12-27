from world import world

BIKE = "bike:1.8"


def with_deck(metres, seats=10):
    """A sailing with that deck, which gets the number S005."""
    w = world()
    w.add("BRN-ULS", "05-07 10:00", seats, metres)
    return w


def club():
    """Eight cyclists on a deck of 20 m. With their gaps the bikes take 18.4 m."""
    w = with_deck("20", 40)
    for n in range(1, 9):
        w.book("S005", f"Rider {n}", 1, 0, 0, BIKE)
    return w


def load(w):
    return w.line("S005", "report", "load", "--from", "2031-05-07", "--to", "2031-05-07")


def test_d_ninth_bike():
    """ADR-0012 and the README: each vehicle takes its own length plus 0.5 m, bikes too. So 1.6 m are free, and a ninth needs 2.3 m."""
    w = club()
    w.refused(*w.booking("S005", "Rider 9", 1, 0, 0, BIKE))
    assert "18.4/20.0 m" in load(w)


def test_d_not_by_a_move():
    """ADR-0012 and the README: never more on the deck than its length, also for who comes from another sailing."""
    w = club()
    number = w.book("S002", "Rider 9", 1, 0, 0, BIKE)
    w.refused("change", number, "S005")


def test_d_goes_on_the_list():
    """ADR-0012 and the README: there is no place for a ninth bike, so with `--wait` its rider waits."""
    w = club()
    assert w.book("S005", "Rider 9", 1, 0, 0, BIKE, "--wait") == "W0001"


def test_d_bike_next_to_a_car():
    """ADR-0012 and the README: a car of 4.5 m leaves 2.0 m of 7 m. That is enough for a bike of 1.5 m with its gap, and not for one of 1.8 m."""
    w = with_deck("7")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused(*w.booking("S005", "Bo Lund", 1, 0, 0, BIKE))
    w.book("S005", "Bo Lund", 1, 0, 0, "bike:1.5")


def test_d_free_deck():
    """ADR-0012 and the README: `sailing list` shows the deck that is free, without the gap of the bike."""
    w = world()
    w.book("S001", "Ada Holm", 1, 0, 0, BIKE)
    assert "27.7 m" in w.line("S001", "sailing", "list")


def test_b_people_without_bikes():
    """The README: who has no vehicle needs a seat only."""
    w = club()
    w.book("S005", "Fay Dunn", 3)
    assert "11/40 people" in load(w)


def test_b_cars_keep_their_gap():
    """The README: each vehicle takes its own length plus 0.5 m. The sentences speak of bikes only."""
    w = with_deck("9.5")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused(*w.booking("S005", "Bo Lund", 1, 0, 0, "car:4.5"))
    w.book("S005", "Bo Lund", 1, 0, 0, "car:4.0")
