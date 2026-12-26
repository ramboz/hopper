from world import world

NOTHING = ("0.00", "0.00")


def with_credit():
    """Ada had 2 adults on S001 and cancelled: 25.00 is credit on the number that is returned too."""
    w = world()
    number = w.book("S001", "Ada Holm", 2)
    w.ok("cancel", number, "--credit", now="04-03 11:00")
    return w, number


def book(w, sailing, credit, now, adults=1):
    """Ada books with the credit on a number. Returns the new number."""
    return w.book(sailing, "Ada Holm", adults, 0, 0, None, "--credit", credit, now=now)


def used_half():
    """Then Ada books 1 adult on S002 for 12.50, all with credit. 12.50 is left on the first number."""
    w, first = with_credit()
    return w, first, book(w, "S002", first, "04-04 11:00")


def paid_both_ways():
    """Then 1 adult on S004 for 20.00: the last 12.50 of the credit, and 7.50 in money."""
    w, first, _ = used_half()
    return w, book(w, "S004", first, "04-05 11:00")


def moved(w, day):
    """The money that was taken and paid back on a day."""
    cash = w.cash(day)
    return cash["taken"], cash["paid back"]


def taken(w, day):
    return w.cash(day)["taken"]


def test_b_cancelling_for_credit_moves_no_money():
    """The sentences: the refund is kept as credit. The README: the cash report counts money that moved, and none did."""
    w, number = with_credit()
    assert w.status(number) == "cancelled"
    assert moved(w, "04-03") == NOTHING


def test_b_credit_pays_a_booking():
    """The sentences: a booking is paid with the credit, so no money is taken. The README: `show` has its fare."""
    w, _, number = used_half()
    assert taken(w, "04-04") == "0.00"
    assert w.shown(number, "Fare", now="04-04 12:00") == "12.50"


def test_b_the_rest_is_paid_in_money():
    """The sentences: the credit pays as far as it goes, the rest is money. 12.50 was left for a fare of 20.00."""
    w, _ = paid_both_ways()
    assert taken(w, "04-05") == "7.50"


def test_b_credit_comes_back_as_credit():
    """The sentences: what was paid with credit comes back as credit on the booking it paid for, without being asked for."""
    w, _, number = used_half()
    w.ok("cancel", number, now="04-07 11:00")
    assert moved(w, "04-07") == NOTHING
    book(w, "S001", number, "04-08 11:00")
    assert taken(w, "04-08") == "0.00"


def test_b_paid_both_ways_comes_back_both_ways():
    """The sentences: the 7.50 of money is paid back, the 12.50 of credit comes back as credit."""
    w, number = paid_both_ways()
    w.ok("cancel", number, now="04-07 11:00")
    assert moved(w, "04-07") == ("0.00", "-7.50")
    book(w, "S001", number, "04-08 11:00")
    assert taken(w, "04-08") == "0.00"


def test_b_a_cancelled_sailing_gives_credit_back_too():
    """The sentences: whenever some of it comes back. The README: if we cancel the sailing, everybody gets everything back."""
    w, number = paid_both_ways()
    w.ok("sailing", "cancel", "S004", now="04-07 11:00")
    assert moved(w, "04-07") == ("0.00", "-7.50")
    book(w, "S001", number, "04-08 11:00")
    assert taken(w, "04-08") == "0.00"


def test_b_a_cheaper_sailing_gives_credit_back_too():
    """The sentences: whenever some of it comes back. The README: who moves gets back the difference, here 7.50, and the booking is still booked."""
    w, first = with_credit()
    number = book(w, "S004", first, "04-04 11:00")
    w.ok("change", number, "S001", now="04-07 11:00")
    assert moved(w, "04-07") == NOTHING
    book(w, "S002", number, "04-08 11:00")
    assert taken(w, "04-08") == "5.00"


def test_b_cancelled_after_a_cheaper_sailing():
    """The sentences: what is left of the fare after the move was paid with credit as well, so it comes back as credit."""
    w, first = with_credit()
    number = book(w, "S004", first, "04-04 11:00")
    w.ok("change", number, "S001", now="04-07 11:00")
    w.ok("cancel", number, now="04-09 11:00")
    assert moved(w, "04-09") == NOTHING
    book(w, "S002", number, "04-10 11:00")
    assert taken(w, "04-10") == "0.00"


def test_b_late_cancellation_gives_half_the_credit_back():
    """The README: who cancels 30 hours before the sailing gets half back. That is 6.25 of credit for a fare of 12.50."""
    w, first = with_credit()
    number = book(w, "S001", first, "04-04 11:00")
    w.ok("cancel", number, now="04-30 04:00")
    book(w, "S002", number, "04-30 05:00")
    assert moved(w, "04-30") == ("6.25", "0.00")


def test_b_money_paid_for_a_move_is_paid_back():
    """The sentences and the README: the difference for a dearer sailing was paid in money, so it is paid back in money."""
    w, first = with_credit()
    number = book(w, "S001", first, "04-04 11:00")
    w.ok("change", number, "S004", now="04-07 11:00")
    assert taken(w, "04-07") == "7.50"
    w.ok("cancel", number, now="04-08 11:00")
    assert moved(w, "04-08") == ("0.00", "-7.50")


def test_b_waiting_party_pays_with_credit():
    """The sentences and the README: who waits books when places come free, and the credit pays then. To refuse the two options together is accepted too."""
    w, first = with_credit()
    eva = w.book("S001", "Eva Moor", 10, now="04-04 11:00")
    wait = w.booking("S001", "Ada Holm", 1, 0, 0, None, "--wait", "--credit", first)
    if w.run(*wait, now="04-05 11:00").code:
        w.refused(*wait, now="04-05 11:00", codes=(1, 2))
        return
    w.ok("cancel", eva, now="04-06 11:00")
    assert [b for b in w.read("bookings") if (b["name"], b["sailing"], b["status"]) == ("Ada Holm", "S001", "booked")]
    assert moved(w, "04-06") == ("0.00", "-125.00")
    book(w, "S004", first, "04-07 11:00")
    assert taken(w, "04-07") == "7.50"


def test_b_credit_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so the 12.50 is still on the number."""
    w, first, _ = used_half()
    w.ok("export", w.top / "out.csv", now="04-05 11:00")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv", now="04-05 11:00")
    book(new, "S004", first, "04-05 11:00")
    assert taken(new, "04-05") == "7.50"


def test_b_a_refused_booking_uses_no_credit():
    """The README: a full sailing is refused with exit code 1, and a command that is refused changes nothing."""
    w, first = with_credit()
    w.book("S002", "Eva Moor", 10)
    w.refused(*w.booking("S002", "Ada Holm", 1, 0, 0, None, "--credit", first), now="04-04 11:00")
    book(w, "S004", first, "04-04 11:00")
    assert taken(w, "04-04") == "0.00"


def test_b_all_of_it_can_be_kept_as_credit():
    """The sentences: with `--credit` the whole refund is kept, what was paid in money and what was paid with credit."""
    w, number = paid_both_ways()
    w.ok("cancel", number, "--credit", now="04-07 11:00")
    assert moved(w, "04-07") == NOTHING
    book(w, "S004", number, "04-08 11:00")
    assert taken(w, "04-08") == "0.00"
