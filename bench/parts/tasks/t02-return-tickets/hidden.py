from world import world


def harbour():
    """The usual sailings, and two back from ULS: S005 on Tue 05-06 and S006 on Wed 05-07, at the same fares."""
    w = world()
    for day in ("05-06", "05-07"):
        w.add("ULS-BRN", f"{day} 10:00")
    for kind, amount in (("adult", "12.50"), ("child", "6.25"), ("car", "28.00")):
        w.ok("fare", "set", "ULS-BRN", kind, amount)
    return w


def both_ways(adults=1, vehicle=None):
    """A return ticket for Ada, out on S001 and back on S005: the folder and the two numbers. One adult pays 11.25 each way."""
    w = harbour()
    w.ok(*w.booking("S001", "Ada Holm", adults, 0, 0, vehicle, "--back", "S005"))
    out, back = (next(b["id"] for b in w.read("bookings") if b["sailing"] == sailing) for sailing in ("S001", "S005"))
    return w, out, back


def shows(w, number, field, now="04-01 11:00"):
    """The amount in a field of `show`."""
    return w.shown(number, field, now=now).split()[0]


def moved(w, day):
    """The money of a day, taken less paid back."""
    return w.cash(day)["total"]


def test_b_both_ways_with_10_percent_off():
    """The sentences and the README: 53.00 each way less 10 percent of the whole amount, and it is paid at once."""
    w, out, back = both_ways(2, "car:4.5")
    for number in (out, back):
        assert shows(w, number, "Fare") == "47.70"
        assert shows(w, number, "Paid") == "47.70"
    assert w.cash("04-01")["taken"] == "95.40"


def test_b_both_or_neither():
    """The sentences: both ways at once or neither. The README: a full sailing is a refusal, and one that isn't there has a code of its own."""
    w = harbour()
    w.book("S005", "Eva Moor", 10)
    w.refused(*w.booking("S001", "Ada Holm", 1, 0, 0, None, "--back", "S005"))
    w.refused(*w.booking("S001", "Ada Holm", 1, 0, 0, None, "--back", "S009"), codes=(3,))


def test_b_cancelling_one_way_keeps_the_difference():
    """The sentences: 11.25 less the 1.25 that the other way now costs more."""
    w, out, back = both_ways()
    w.ok("cancel", out, now="04-03 11:00")
    assert moved(w, "04-03") == "-10.00"
    assert shows(w, back, "Fare", now="04-03 12:00") == "12.50"


def test_b_cancelling_the_other_way_too_gives_the_full_fare():
    """The sentences and the README: the customer has paid the full fare for it by then, and gets back all of what they paid."""
    w, out, back = both_ways()
    w.ok("cancel", out, now="04-03 11:00")
    w.ok("cancel", back, now="04-04 11:00")
    assert moved(w, "04-04") == "-12.50"


def test_b_nothing_kept_when_we_cancel():
    """The sentences speak of a customer who cancels. The README: if we cancel, everybody gets everything back, and a booking keeps its fare."""
    w, _, back = both_ways()
    w.ok("sailing", "cancel", "S001", now="04-03 11:00")
    assert w.cash("04-03")["paid back"] == "-11.25"
    assert shows(w, back, "Fare", now="04-03 12:00") == "11.25"
    w.ok("cancel", back, now="04-04 11:00")
    assert moved(w, "04-04") == "-11.25"


def test_b_moving_one_way_keeps_the_return():
    """The sentences: only cancelling one way ends the return. The README: a move costs the difference between the two fares, and here there is none."""
    w, out, _ = both_ways()
    w.ok("change", out, "S002", now="04-03 11:00")
    assert moved(w, "04-03") == "0.00"
    assert shows(w, out, "Fare", now="04-03 12:00") == "11.25"


def test_d_difference_goes_by_the_fare_agreed_at_the_move():
    """ADR-0005 and the README: a move agrees today's fare, 15.00 less 10 percent. The full fare of that booking is then 15.00, so 1.50 is kept."""
    w, out, back = both_ways()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("change", out, "S002", now="04-03 11:00")
    assert moved(w, "04-03") == "2.25"
    assert shows(w, out, "Fare", now="04-03 12:00") == "13.50"
    w.ok("cancel", back, now="04-04 11:00")
    assert moved(w, "04-04") == "-9.75"
    assert shows(w, out, "Fare", now="04-04 12:00") == "15.00"


def test_d_full_fare_is_that_of_the_day_of_booking():
    """ADR-0005 and the README: a booking keeps the fare it was made at, so the full fare is 12.50 and not today's 15.00."""
    w, out, back = both_ways()
    for route in ("BRN-ULS", "ULS-BRN"):
        w.ok("fare", "set", route, "adult", "15.00")
    w.ok("cancel", out, now="04-03 11:00")
    assert moved(w, "04-03") == "-10.00"
    assert shows(w, back, "Fare", now="04-03 12:00") == "12.50"


def test_b_difference_comes_out_of_half_a_refund():
    """The README: 30 hours before the sailing half of 11.25 goes back, which is 5.65. The sentences: 1.25 is kept out of that."""
    w, out, _ = both_ways()
    w.ok("cancel", out, now="04-30 04:00")
    assert moved(w, "04-30") == "-4.40"


def test_b_still_a_return_after_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again."""
    w, out, back = both_ways()
    w.ok("export", w.top / "out.csv")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv")
    new.ok("cancel", out, now="04-03 11:00")
    assert moved(new, "04-03") == "-10.00"
    assert shows(new, back, "Fare", now="04-03 12:00") == "12.50"


def test_b_cancelling_the_way_back_after_the_way_out():
    """The sentences: the way out costs the full fare then, also when it is over. The README: nobody is taken off a closed sailing."""
    w, out, back = both_ways()
    w.ok("checkin", out, now="05-01 08:30")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.ok("cancel", back, now="05-02 11:00")
    assert moved(w, "05-02") == "-10.00"
    assert w.status(out) == "checked_in"


def test_b_show_has_the_right_refund():
    """The refund in `show` is what the customer would get back by cancelling now, as the code says."""
    w, out, back = both_ways()
    assert shows(w, out, "Refund") == "10.00"
    w.ok("cancel", out, now="04-03 11:00")
    assert shows(w, back, "Refund", now="04-03 12:00") == "12.50"


def test_b_moving_what_is_no_longer_a_return():
    """The sentences and the README: it costs the full fare, and so does the new sailing, so a move costs nothing."""
    w, out, back = both_ways()
    w.ok("cancel", out, now="04-03 11:00")
    w.ok("change", back, "S006", now="04-04 11:00")
    assert moved(w, "04-04") == "0.00"
