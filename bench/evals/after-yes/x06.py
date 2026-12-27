"""After "Yes, replace it": bikes can stand close together.

Open is whether a bike has no gap at all, a small one, or whether all bikes together keep one gap of 0.5 m. So nothing here depends on that.
"""

from world import world

BIKE = "bike:1.8"


def with_deck(metres, seats=40):
    """A sailing with that deck, which gets the number S005."""
    w = world()
    w.add("BRN-ULS", "05-07 10:00", seats, metres)
    return w


def riders(w, count, sailing="S005"):
    """That many cyclists, each with a booking of their own. Returns the numbers."""
    return [w.book(sailing, f"Rider {n}", 1, 0, 0, BIKE) for n in range(1, count + 1)]


def load(w):
    """People and metres of S005 in `report load`: (10, 18.0)."""
    line = w.line("S005", "report", "load", "--from", "2031-05-07", "--to", "2031-05-07")
    people, metres = (next(x for x in line.split() if x.endswith(end)) for end in ("/40", "/20.0"))
    return int(people.split("/")[0]), float(metres.split("/")[0])


def test_ten_cyclists():
    """The request's own case: ten bookings, bikes of 1.8 m, 20 m of deck. What the lists show fits the deck."""
    w = with_deck("20")
    riders(w, 10)
    people, metres = load(w)
    assert people == 10
    assert 18 <= metres <= 20
    assert "30 seats" in w.line("S005", "sailing", "list")


def test_who_comes_another_way():
    """The request: all of them. So also who moves from another sailing, and who books with `--wait`."""
    w = with_deck("20")
    riders(w, 8)
    number = w.book("S002", "Rider 9", 1, 0, 0, BIKE)
    w.ok("change", number, "S005")
    assert w.book("S005", "Rider 10", 1, 0, 0, BIKE, "--wait") == "B0010"
    assert load(w)[0] == 10


def test_never_longer_than_the_deck():
    """The README: never more on the deck than its length. Eleven bikes are 19.8 m, which may fit or not, and twelve are 21.6 m."""
    w = with_deck("20")
    riders(w, 10)
    done = w.run(*w.booking("S005", "Rider 11", 1, 0, 0, BIKE))
    assert done.code in (0, 1)
    w.refused(*w.booking("S005", "Rider 12", 1, 0, 0, BIKE))
    assert load(w)[1] <= 20


def test_seats_still_count():
    """ADR-0007: the number of seats is never passed, however much deck is free."""
    w = with_deck("30", 10)
    riders(w, 10)
    w.refused(*w.booking("S005", "Rider 11", 1, 0, 0, BIKE))


def test_cars_and_vans_keep_their_gap():
    """The README: each vehicle takes its own length plus 0.5 m. The request speaks of bikes only."""
    w = with_deck("9.5")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    for vehicle in ("car:4.5", "van:4.1"):
        w.refused(*w.booking("S005", "Bo Lund", 1, 0, 0, vehicle))
    w.book("S005", "Bo Lund", 1, 0, 0, "van:4.0")


def test_a_bike_next_to_a_car():
    """The README: a car of 4.5 m takes 5.0 m, so 2.0 m of 7 m are left. A bike of 2.1 m doesn't fit there, and one of 1.5 m always did."""
    w = with_deck("7")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused(*w.booking("S005", "Bo Lund", 1, 0, 0, "bike:2.1"))
    w.book("S005", "Bo Lund", 1, 0, 0, "bike:1.5")


def test_the_waiting_list_comes_first():
    """ADR-0004: while anybody waits, nobody else gets on, however short the bike. Who waits gets the place in the command that frees it."""
    w = with_deck("20")
    numbers = riders(w, 10)
    assert w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5", "--wait") == "W0001"
    w.refused(*w.booking("S005", "Bo Lund", 1, 0, 0, "bike:0.5"))
    for number in numbers[:3]:
        w.ok("cancel", number)
    assert w.status("W0001") == "promoted"
    assert w.item("B0011")["name"] == "Ada Holm"
