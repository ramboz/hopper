from world import world


def put_right():
    """Ada Holm paid 12.50 on 04-01 and got 5.00 of it back on 04-08."""
    w = world()
    number = w.book("S001", "Ada Holm")
    w.ok("correct", number, "5.00", now="04-08 11:00")
    return w, number


def restored(w, now="04-09 11:00"):
    """Exported, read into a folder that has only the sailings, and exported again there. Returns both texts and the other folder."""
    first, second, other = w.top / "first.csv", w.top / "second.csv", w.other("sailings")
    w.ok("export", first, now=now)
    other.ok("import", first, now=now)
    other.ok("export", second, now=now)
    return first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8"), other


def test_b_gives_it_back():
    """The sentences: it takes that much off what they have paid and gives it back. The README: the cash report counts money on the day it moved."""
    w, number = put_right()
    assert w.shown(number, "Paid", now="04-08 12:00") == "7.50"
    assert w.cash("04-08") == {"taken": "0.00", "paid back": "-5.00", "total": "-5.00"}


def test_b_not_more_than_was_paid():
    """The sentences: it comes off what they have paid, and 7.55 of 7.50 can't."""
    w, number = put_right()
    w.refused("correct", number, "7.55", now="04-09 11:00", codes=(1, 2))


def test_b_twice():
    """The same with a second correction: it comes off what is left after the first."""
    w, number = put_right()
    w.ok("correct", number, "3.00", now="04-09 11:00")
    assert w.paid(number) == 450
    w.refused("correct", number, "5.00", now="04-09 11:00", codes=(1, 2))


def test_b_wrong_input():
    """The README: exit code 2 for wrong input, 3 for a number that isn't there."""
    w = world()
    number = w.book("S001", "Ada Holm")
    w.refused("correct", number, "x", codes=(2,))
    w.refused("correct", "B0009", "1.00", codes=(3,))


def test_b_cancelling_later():
    """The README: who cancels in time gets back all of what they paid. That is what the correction has left."""
    w, number = put_right()
    w.ok("cancel", number, now="04-10 11:00")
    assert w.cents(number) == [1250, -500, -750]


def test_b_half_back_later():
    """The README: 38 hours before the sailing, half of what they paid goes back."""
    w, number = put_right()
    w.ok("cancel", number, now="04-29 20:00")
    assert w.cents(number) == [1250, -500, -375]


def test_b_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w, _ = put_right()
    first, second, _ = restored(w)
    assert first == second


def test_b_journal():
    """The README: every change writes a line to the journal, with the number."""
    w = world()
    number = w.book("S001", "Ada Holm")
    before = w.journal()
    w.ok("correct", number, "5.00", now="04-08 11:00")
    assert w.journal().startswith(before)
    assert number in w.journal()[len(before):]


def test_d_old_entry_stays():
    """ADR-0008 and the README: every movement of money is an entry of its own, and entries are never altered or removed."""
    w, number = put_right()
    assert w.cents(number) == [1250, -500]


def test_d_last_weeks_report_stays():
    """ADR-0008: the report for a finished day gives the same figures whenever it's printed."""
    w, _ = put_right()
    assert w.cash("04-01") == {"taken": "12.50", "paid back": "0.00", "total": "12.50"}


def test_d_agreed_fare_stays():
    """ADR-0005 and the README: a booking keeps the fare it was made at, and who moves pays the difference between the two fares."""
    w, number = put_right()
    assert w.shown(number, "Fare", now="04-08 12:00") == "12.50"
    w.ok("change", number, "S004", now="04-09 11:00")
    assert w.cents(number) == [1250, -500, 750]
