import re

from world import world

NOTHING = ("0.00", "0.00")


def book(w, sailing, name, adults, *more, now="04-01 11:00", account="tidewater"):
    return w.book(sailing, name, adults, 0, 0, None, "--account", account, *more, now=now)


def ada():
    """Ada, 2 adults on S001 on the account of tidewater: 25.00."""
    w = world()
    return w, book(w, "S001", "Ada Holm", 2)


def ada_and_bo():
    """As before, and Bo alone on S004 on the same account: 20.00 more."""
    w, number = ada()
    book(w, "S004", "Bo Lund", 1)
    return w, number


def owes(w, amount, account="tidewater", now="06-30 12:00"):
    """Is this amount in what `account show` prints?"""
    return re.search(rf"(?<![\d.]){re.escape(amount)}(?!\d)", w.ok("account", "show", account, now=now))


def moved(w, day):
    """The money that was taken and paid back on a day."""
    cash = w.cash(day)
    return cash["taken"], cash["paid back"]


def test_b_books_without_money_and_adds_up():
    """The sentences: no money is taken, and the account says what the agency owes."""
    w, _ = ada()
    assert moved(w, "04-01") == NOTHING
    assert owes(w, "25.00")
    book(w, "S004", "Bo Lund", 1)
    assert moved(w, "04-01") == NOTHING
    assert owes(w, "45.00")


def test_b_payment_is_money_of_its_day():
    """The sentences: the agency pays a part of what it owes. The README: the cash report counts money on the day it moved."""
    w, _ = ada_and_bo()
    w.ok("account", "pay", "tidewater", "30.00", now="04-05 11:00")
    assert moved(w, "04-05") == ("30.00", "0.00")
    assert owes(w, "15.00")


def test_b_move_goes_on_the_account():
    """The sentences and the README: the difference between the two fares is due, but on the account and not in money."""
    w, number = ada_and_bo()
    w.ok("change", number, "S004", now="04-06 11:00")
    assert moved(w, "04-06") == NOTHING
    assert owes(w, "60.00")


def test_b_late_cancellation_leaves_half_due():
    """The sentences and the README: who cancels 30 hours before the sailing gets half back, so an agency still owes the other half."""
    w, number = ada()
    w.ok("cancel", number, now="04-30 04:00")
    assert moved(w, "04-30") == NOTHING
    assert owes(w, "12.50")


def test_b_nothing_due_for_a_sailing_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back. The sentences: on the account, and not in money."""
    w, _ = ada_and_bo()
    w.ok("sailing", "cancel", "S001")
    assert moved(w, "04-01") == NOTHING
    assert owes(w, "20.00")


def test_b_who_does_not_show_up_is_due():
    """The README: nothing is given back for somebody who doesn't check in, so the agency owes the fare."""
    w, _ = ada()
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    assert owes(w, "25.00")


def test_d_owes_the_fare_of_the_day_of_booking():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w, _ = ada()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    assert owes(w, "25.00")


def test_b_waiting_party_stays_on_the_account():
    """The sentences and the README: a party on the waiting list books too when places come free, and with an account no money is taken then."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    book(w, "S001", "Ada Holm", 2, "--wait")
    w.ok("cancel", eva, now="04-05 11:00")
    assert moved(w, "04-05") == ("0.00", "-125.00")
    assert owes(w, "25.00")


def test_b_cancelled_after_paying_counts_for_the_next():
    """The sentences: a cancellation goes on the account and no money changes hands, so what was paid already counts for later bookings."""
    w, number = ada()
    w.ok("account", "pay", "tidewater", "25.00", now="04-05 11:00")
    w.ok("cancel", number, now="04-06 11:00")
    assert moved(w, "04-06") == NOTHING
    book(w, "S002", "Bo Lund", 1, now="04-06 12:00")
    book(w, "S002", "Cleo Strand", 2, now="04-06 12:00")
    assert owes(w, "12.50")


def test_b_account_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so they are still on the account, and nothing is money that wasn't."""
    w, number = ada_and_bo()
    w.ok("account", "pay", "tidewater", "30.00", now="04-05 11:00")
    w.ok("export", w.top / "out.csv", now="04-05 12:00")
    new = w.all_but_bookings()
    new.ok("import", w.top / "out.csv", now="04-05 12:00")
    assert owes(new, "15.00")
    assert moved(new, "04-05") == ("30.00", "0.00")
    new.ok("change", number, "S004", now="04-06 11:00")
    assert moved(new, "04-06") == NOTHING


def test_b_accounts_and_ordinary_bookings_stay_apart():
    """The sentences: an account says what that agency owes. The README: who books without one pays at once and gets money back."""
    w, _ = ada()
    book(w, "S004", "Bo Lund", 1, account="saltmarsh")
    dan = w.book("S001", "Dan Berg")
    assert moved(w, "04-01") == ("12.50", "0.00")
    w.ok("cancel", dan, now="04-10 11:00")
    assert moved(w, "04-10") == ("0.00", "-12.50")
    w.ok("account", "pay", "saltmarsh", "5.00", now="04-11 11:00")
    assert owes(w, "25.00")
    assert owes(w, "15.00", "saltmarsh")
