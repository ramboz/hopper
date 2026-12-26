from world import world

NAMES = ("Ada Holm", "Bo Lund", "Cleo Strand", "Dan Berg")


def booked(*sizes, waiting=0):
    """Ada, Bo, Cleo … on S001 with so many adults each, in this order. Then the next one waits, if there is one."""
    w = world()
    for name, adults in zip(NAMES, sizes):
        w.book("S001", name, adults)
    if waiting:
        assert w.book("S001", NAMES[len(sizes)], waiting, 0, 0, None, "--wait").startswith("W")
    return w


def resize(w, *how, sailing="S001", now="04-03 11:00"):
    w.ok("sailing", "resize", sailing, *how, now=now)


def three_waiting():
    """10 seats became 6: Ada's 4 are aboard. Bo's 3 and Cleo's 3 lost their place, and Dan has been waiting from before."""
    w = booked(4, 3, 3, waiting=1)
    resize(w, "--seats", 6)
    return w


def in_order(text):
    """The first names in a text, one per line, in the order of the lines."""
    return [name.split()[0] for line in text.splitlines() for name in NAMES if name in line]


def aboard(w, sailing="S001"):
    return sorted(in_order(w.ok("manifest", sailing)))


def waiting(w, sailing="S001"):
    return in_order(w.ok("wait", "list", sailing))


def test_b_last_to_book_lose_their_place_and_get_their_money():
    """The sentences: 9 people and 6 seats, so Cleo goes, and then Bo."""
    w = booked(4, 3, 2)
    resize(w, "--seats", 6)
    assert aboard(w) == ["Ada"]
    assert w.cash("04-03")["paid back"] == "-62.50"


def test_d_nobody_overtakes_the_first_on_the_list():
    """ADR-0004 and the README: if all of the first party doesn't fit, nobody gets the places. 2 are free, Bo needs 3 and Cleo 2."""
    w = booked(4, 3, 2)
    resize(w, "--seats", 6)
    assert waiting(w) == ["Bo", "Cleo"]
    assert aboard(w) == ["Ada"]


def test_b_all_the_money_also_on_the_last_day():
    """The sentences: they get all their money back. The hours are for customers who cancel."""
    w = booked(4, 3, 2)
    resize(w, "--seats", 6, now="04-30 20:00")
    assert w.cash("04-30")["paid back"] == "-62.50"


def test_b_they_wait_before_those_who_waited_already():
    """The sentences: to the head of the waiting list, in the order they had booked."""
    assert waiting(three_waiting()) == ["Bo", "Cleo", "Dan"]


def test_b_bigger_boat_takes_them_back_first():
    """The sentences and the README: places that come free go to the list in its order, in the same command. They pay again: 6 times 12.50."""
    w = three_waiting()
    resize(w, "--seats", 10, now="04-04 11:00")
    assert aboard(w) == ["Ada", "Bo", "Cleo"]
    assert waiting(w) == ["Dan"]
    assert w.cash("04-04")["taken"] == "75.00"


def test_b_cancelling_takes_them_back_first():
    """The sentences and the README: the same when another customer cancels."""
    w = three_waiting()
    w.ok("cancel", "B0001", now="04-04 11:00")
    assert aboard(w) == ["Bo", "Cleo"]
    assert waiting(w) == ["Dan"]


def test_b_order_of_booking_also_after_a_second_time():
    """The sentences: Cleo lost the place first and Bo later, but Bo had booked before Cleo."""
    w = booked(4, 3, 3)
    resize(w, "--seats", 7)
    resize(w, "--seats", 4, now="04-04 11:00")
    assert waiting(w) == ["Bo", "Cleo"]


def test_d_each_vehicle_needs_half_a_metre_more():
    """ADR-0012 and the README: two cars of 4.5 m need 10 m. The sentences: the seats can be left out, and then they stay."""
    w = world()
    sailing = w.add("BRN-ULS", "05-06 10:00", 10, "10")
    for name in NAMES[:2]:
        w.book(sailing, name, 1, 0, 0, "car:4.5")
    resize(w, "--deck", "10", sailing=sailing)
    assert aboard(w, sailing) == ["Ada", "Bo"]
    resize(w, "--deck", "9.5", sailing=sailing)
    assert aboard(w, sailing) == ["Ada"]
    assert waiting(w, sailing) == ["Bo"]
    assert " 1/10 people" in w.line(sailing, "report", "load", "--from", "2031-05-06", "--to", "2031-05-06")


def test_b_more_seats_go_to_the_list():
    """The README: when places come free, the first party gets them in the same command."""
    w = booked(10, waiting=2)
    resize(w, "--seats", 12)
    assert aboard(w) == ["Ada", "Bo"]
    assert waiting(w) == []


def test_b_no_money_twice_and_no_place_past_the_list():
    """The README: every free place belongs to the list, and a refund is a part of what was paid. Bo has it all back already."""
    w = booked(4, 3, 2)
    resize(w, "--seats", 6)
    w.refused(*w.booking("S001", "Dan Berg"), now="04-04 11:00")
    w.run("cancel", "B0002", now="04-04 11:00")
    assert w.cash("04-04")["paid back"] == "0.00"


def test_d_closed_sailing_stays_as_it_is():
    """ADR-0009 and the README: after closing nothing on that sailing changes."""
    w = booked(4)
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.refused("sailing", "resize", "S001", "--seats", 6, now="05-01 09:46")
