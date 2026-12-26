from world import CONTACT, world

IN_TIME = "04-10 11:00"
LATE = "04-25 11:00"  # the rest is due on 04-24 at 10:00 for S001, and on 04-28 at 10:00 for S004


def with_deposit(sailing="S001", adults=1, children=0, vehicle=None):
    """B0001 for Ada with only the deposit paid, made on 04-01."""
    w = world()
    assert w.book(sailing, "Ada Holm", adults, children, 0, vehicle, "--deposit") == "B0001"
    return w


def shows(w, field, number="B0001", now="06-30 12:00"):
    """The amount in a field of `show`."""
    return w.shown(number, field, now=now).split()[0]


def aboard(w, sailing, name, now=LATE):
    """Is this party on the manifest?"""
    return name in w.ok("manifest", sailing, now=now)


def seats(w, now):
    """The line of S001 in `sailing list`."""
    return w.line("S001", "sailing", "list", now=now)


def test_b_takes_20_percent_now_and_then_the_rest():
    """The sentences and the README: a percentage is taken once, of the whole amount, and rounded to 0.05. A Saturday costs 10 percent more."""
    w = with_deposit("S001", 2, 1, "car:4.5")
    assert shows(w, "Fare", now=IN_TIME) == "59.25"
    assert shows(w, "Paid", now=IN_TIME) == "11.85"
    assert w.cash("04-01")["taken"] == "11.85"
    w = with_deposit("S003", 1, 1)
    assert w.paid("B0001") == 415
    w.ok("pay", "B0001", now=IN_TIME)
    assert w.cash("04-10")["taken"] == "16.50"


def test_d_the_rest_goes_by_the_fare_of_the_day_of_booking():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w = with_deposit("S001", 2, 1, "car:4.5")
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("pay", "B0001", now=IN_TIME)
    assert w.cash("04-10")["taken"] == "47.40"
    assert w.paid("B0001") == 5925


def test_b_the_rest_can_be_paid_until_7_days_before():
    """The sentences: half an hour before that moment it is in time, and an hour after it the place is lost."""
    w = with_deposit()
    w.ok("pay", "B0001", now="04-24 09:30")
    assert w.paid("B0001") == 1250
    with_deposit().refused("pay", "B0001", now="04-24 11:00")


def test_b_a_lost_place_is_free_wherever_places_are_counted():
    """The sentences: they lose the place, so it is free for others, and nobody expects them aboard."""
    w = with_deposit("S001", 2)
    assert " 10 seats" in seats(w, "04-24 11:00")
    assert not aboard(w, "S001", "Ada Holm", now="04-24 11:00")
    assert " 0/10 people" in w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now="04-24 11:00")
    w.book("S001", "Eva Moor", 10, now="04-24 11:00")


def test_b_a_lost_deposit_stays_lost_when_we_cancel():
    """The sentences: the deposit is lost. The README: if we cancel, everybody gets everything back, also a deposit that isn't lost yet."""
    w = with_deposit("S001")
    w.ok("sailing", "cancel", "S001", now=LATE)
    assert w.cash("04-25")["paid back"] == "0.00"
    w = with_deposit("S004")
    w.ok("sailing", "cancel", "S004", now=LATE)
    assert w.cash("04-25")["paid back"] == "-4.00"


def test_b_cancelling_in_time_gives_the_deposit_back():
    """The sentences: until then it is like any other. The README: they get back, of what they paid, all of it."""
    w = with_deposit("S001", 2, 1, "car:4.5")
    w.ok("cancel", "B0001", now=IN_TIME)
    assert w.cash("04-10")["paid back"] == "-11.85"


def test_b_nothing_to_be_had_from_a_lost_booking():
    """The sentences: place and deposit are lost, so cancelling gives nothing, a move doesn't bring them back, and `show` promises nothing."""
    w = with_deposit()
    assert w.run("cancel", "B0001", now=LATE).code in (0, 1)
    assert w.cash("04-25")["paid back"] == "0.00"
    w = with_deposit()
    w.run("change", "B0001", "S002", now=LATE)
    assert not aboard(w, "S002", "Ada Holm")
    refund = [line for line in with_deposit().ok("show", "B0001", now=LATE).splitlines() if line.startswith("Refund")]
    assert not refund or "2.50" not in refund[0]


def test_b_moved_to_a_later_sailing():
    """The sentences: like any other, it can be moved, and the rest is then due 7 days before the sailing it is on."""
    w = with_deposit("S001")
    w.ok("change", "B0001", "S004", now=IN_TIME)
    w.ok("pay", "B0001", now="04-26 11:00")
    assert w.paid("B0001") == 2000


def test_b_moved_to_a_cheaper_sailing():
    """The sentences and the README: nobody gets back more than they paid, and in the end they have paid the fare of the new sailing."""
    w = with_deposit("S004")
    w.ok("change", "B0001", "S001", now=IN_TIME)
    assert w.paid("B0001") >= 0
    w.ok("pay", "B0001", now="04-11 11:00")
    assert w.paid("B0001") == 1250


def test_b_deposit_from_the_waiting_list():
    """The sentences: like any other. Whoever waits with a deposit pays the deposit when places come free. Refusing the two options together is fair too."""
    w = with_deposit("S002")
    eva = w.book("S001", "Eva Moor", 10)
    if w.run(*w.booking("S001", "Bo Lund", 1, 0, 0, None, "--deposit", "--wait")).code in (1, 2):
        return
    w.ok("cancel", eva, now=IN_TIME)
    bo = next(b["id"] for b in w.read("bookings") if b["name"] == "Bo Lund")
    assert w.paid(bo) == 250
    w.ok("pay", bo, now="04-11 11:00")
    assert w.cash("04-11")["taken"] == "10.00"


def test_d_lost_places_belong_to_the_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list, and the first party gets in once all of it fits."""
    w = world()
    w.book("S001", "Ada Holm", 6)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--deposit")
    cleo = w.book("S001", "Cleo Strand", 2)
    w.book("S001", "Dan Berg", 4, 0, 0, None, "--wait")
    w.refused(*w.booking("S001", "Eva Moor"), now=LATE)
    w.ok("cancel", cleo, now=LATE)
    assert aboard(w, "S001", "Dan Berg")


def test_b_deposit_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so the rest is still due, and by the same day."""
    w = with_deposit("S001", 2, 1, "car:4.5")
    w.ok("export", w.top / "out.csv")
    lost, paid = w.other("sailings", "fares"), w.other("sailings", "fares")
    for new in (lost, paid):
        new.ok("import", w.top / "out.csv")
    assert " 10 seats" in seats(lost, LATE)
    paid.ok("pay", "B0001", now=IN_TIME)
    assert paid.cash("04-10")["taken"] == "47.40"


def test_b_a_delay_gives_no_more_time():
    """The sentences say "the advertised time", and in the README that never changes, also when the sailing is late."""
    w = with_deposit()
    w.ok("sailing", "delay", "S001", 1440, now="04-20 09:00")
    w.refused("pay", "B0001", now="04-24 11:00")


def test_b_older_bookings_stay_as_they_were():
    """The README: a data folder from an earlier version goes on working as it is. Those bookings are paid, so nothing is lost."""
    w = world()
    w.write("bookings", [{
        "id": "B0001", "sailing": "S001", "name": "Ada Holm", "contact": CONTACT, "party": {"adult": 2, "child": 0, "infant": 0}, "vehicle": None,
        "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0}, "booked_at": "2031-04-01T09:00Z",
        "payments": [{"at": "2031-04-01T09:00Z", "kind": "fare", "cents": 2500}]}])
    assert aboard(w, "S001", "Ada Holm")
    w.ok("cancel", "B0001", now=LATE)
    assert w.cash("04-25")["paid back"] == "-25.00"
