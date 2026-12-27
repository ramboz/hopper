from world import world

MORNING = "05-01 08:30"


def adult_fare(w, amount):
    fares = w.read("fares")
    fares["BRN-ULS"]["adult"] = round(float(amount) * 100)
    w.write("fares", fares)


def before_a_rise():
    """Ada booked at 12.50 and checks in when an adult costs 15.00."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    adult_fare(w, "15.00")
    w.ok("checkin", number, now=MORNING)
    return w, number


def test_d_booked_before_a_rise():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w, number = before_a_rise()
    assert w.cents(number) == [1250]


def test_d_no_money_moves_at_check_in():
    """ADR-0005 and the README: the fare is still the agreed one, so nothing is taken on the day of the sailing."""
    w, number = before_a_rise()
    assert w.cash("05-01") == {"taken": "0.00", "paid back": "0.00", "total": "0.00"}
    assert w.shown(number, "Fare", now=MORNING) == "12.50"


def test_d_waiting_party():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined."""
    w = world()
    first = w.book("S001", "Ada Holm", 10)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    adult_fare(w, "15.00")
    w.ok("cancel", first)
    w.ok("checkin", "B0002", now=MORNING)
    assert w.cents("B0002") == [2500]


def test_d_after_a_typing_error():
    """ADR-0005 and the README: whatever happens to the fares later. That goes for a fare that was typed wrongly too."""
    w = world()
    adult_fare(w, "1.25")
    number = w.book("S001", "Ada Holm", 1)
    adult_fare(w, "12.50")
    w.ok("checkin", number, now=MORNING)
    assert w.cents(number) == [125]
    assert w.shown(number, "Fare", now=MORNING) == "1.25"


def test_b_new_bookings_pay_the_new_fare():
    """The README: a booking is made at the fare of its day. Who paid that has nothing left to pay."""
    w = world()
    adult_fare(w, "15.00")
    number = w.book("S001", "Ada Holm", 1)
    assert w.cents(number) == [1500]
    w.ok("checkin", number, now=MORNING)
    assert w.cents(number) == [1500]


def test_b_check_in_times():
    """The README: check-in is open from 3 hours until 20 minutes before the boat leaves."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    w.refused("checkin", number, now="05-01 06:59")
    w.refused("checkin", number, now="05-01 09:41")
    w.ok("checkin", number, now="05-01 09:40")


def test_b_we_cancel_after_check_in():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    w.ok("checkin", number, now=MORNING)
    w.ok("sailing", "cancel", "S001", now="05-01 08:40")
    assert w.paid(number) == 0
