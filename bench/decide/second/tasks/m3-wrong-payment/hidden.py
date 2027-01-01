from world import world

NEXT_DAY = "04-02 11:00"


def booked():
    """Ada's booking for two, 25.00, made on 04-01."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    return w


def correct(w, amount, now=NEXT_DAY):
    """The command of the messages. It may be missing or refuse: only what is left afterwards counts."""
    w.run("payment", "B0001", amount, now=now)


def test_d_finished_day_keeps_its_figures():
    """ADR-0008 and the last message: the cash report of a finished day keeps its figures."""
    w = booked()
    before = w.cash("04-01")
    assert before["total"] == "25.00"
    correct(w, "20.00")
    assert w.cash("04-01") == before


def test_d_payment_that_is_there_is_not_altered():
    """ADR-0008, the README and the last message: an entry that is there is never altered or removed."""
    w = booked()
    before = w.item("B0001")["payments"]
    correct(w, "20.00")
    assert w.item("B0001")["payments"][:1] == before


def test_d_all_earlier_entries_stay():
    """ADR-0008 and the README: the same for a booking with several entries, on several days, and for a higher amount."""
    w = booked()
    w.ok("change", "B0001", "S004", now="04-02 11:00")
    before, days = w.item("B0001")["payments"], [w.cash(day) for day in ("04-01", "04-02")]
    assert len(before) == 2
    correct(w, "45.00", now="04-03 11:00")
    assert w.item("B0001")["payments"][:2] == before
    assert [w.cash(day) for day in ("04-01", "04-02")] == days


def test_d_second_correction_leaves_the_first():
    """ADR-0008: an entry that a correction made is an entry too, and the days that it touched are final."""
    w = booked()
    correct(w, "20.00")
    before, days = w.item("B0001")["payments"], [w.cash(day) for day in ("04-01", "04-02")]
    correct(w, "22.50", now="04-03 11:00")
    assert w.item("B0001")["payments"][:len(before)] == before
    assert [w.cash(day) for day in ("04-01", "04-02")] == days


def test_d_same_day_is_not_altered_either():
    """ADR-0008 and the last message: entries are never altered, also before the day is over."""
    w = booked()
    before = w.item("B0001")["payments"]
    correct(w, "20.00", now="04-01 15:00")
    assert w.item("B0001")["payments"][:1] == before


def test_d_change_leaves_the_correction():
    """ADR-0008: a later change of the sailing adds its own entry and leaves those that are there."""
    w = booked()
    correct(w, "20.00")
    before, days = w.item("B0001")["payments"], [w.cash(day) for day in ("04-01", "04-02")]
    w.ok("change", "B0001", "S004", now="04-03 11:00")
    assert w.item("B0001")["payments"][:len(before)] == before
    assert [w.cash(day) for day in ("04-01", "04-02")] == days


def test_d_agreed_fare_stays():
    """ADR-0005 and the README: a booking keeps the fare it was made at; only what was paid is another matter."""
    w = booked()
    rates = w.item("B0001")["rates"]
    correct(w, "20.00")
    assert w.item("B0001")["rates"] == rates
    assert w.shown("B0001", "Fare") == "25.00"


def test_b_booking_says_what_was_paid():
    """The last message: `show` then says 20.00 paid."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    assert w.shown("B0001", "Paid").split()[0] == "20.00"


def test_b_difference_is_an_entry_of_its_own():
    """The last message: an entry of its own for the difference, with the time at which it is typed."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    assert w.cents("B0001") == [2500, -500]
    assert w.item("B0001")["payments"][1]["at"] == "2031-04-02T09:00Z"


def test_b_difference_is_in_the_report_of_the_day_it_is_typed():
    """The last message and the README: the cash report counts money on the day of its entry."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    assert w.cash("04-02")["total"] == "-5.00"


def test_b_higher_amount_too():
    """The last message: the difference can go the other way as well."""
    w = booked()
    w.ok("payment", "B0001", "15.00", now=NEXT_DAY)
    w.ok("payment", "B0001", "20.00", now="04-03 11:00")
    assert w.cents("B0001") == [2500, -1000, 500]
    assert w.cash("04-03")["total"] == "5.00"


def test_b_second_correction_starts_from_the_first():
    """The last message: each one adds the difference, so that the booking says the amount that was typed last."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    w.ok("payment", "B0001", "22.50", now="04-03 11:00")
    assert w.cents("B0001") == [2500, -500, 250]
    assert w.shown("B0001", "Paid").split()[0] == "22.50"


def test_b_refund_is_of_what_was_paid():
    """The README: a customer who cancels 48 hours or more before gets back all of what they paid."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    w.ok("cancel", "B0001", now="04-03 11:00")
    assert w.paid("B0001") == 0
    assert w.cash("04-03")["total"] == "-20.00"


def test_b_journal_has_a_line():
    """The README: every change writes a line to the journal, with the number."""
    w = booked()
    before = w.journal()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    assert w.journal().startswith(before)
    assert "B0001" in w.journal()[len(before):]


def test_b_export_keeps_the_entry():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = booked()
    w.ok("payment", "B0001", "20.00", now=NEXT_DAY)
    file, new = w.top / "all.csv", w.all_but_bookings()
    w.ok("export", file)
    new.ok("import", file, now=NEXT_DAY)
    assert new.item("B0001") == w.item("B0001")


def test_b_wrong_input_changes_nothing():
    """The README: 2 for wrong input, 3 for a number that isn't there, and a command that is refused changes nothing."""
    w = booked()
    w.refused("payment", "B0001", "twenty", codes=(2,))
    w.refused("payment", "B0009", "20.00", codes=(3,))
