from world import world

NIGHT_BEFORE = "04-30 22:00"  # 12 hours before S001 leaves: an ordinary ticket gets nothing back


def flexible():
    """B0001, 2 adults on S001 with a flexible ticket: 25.00 and 20 percent."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--flex")
    assert w.paid("B0001") == 3000
    return w


def given_back(w, number, *command, now):
    """The cents that this booking gets back by a command."""
    before = w.paid(number)
    w.ok(*command, now=now)
    return before - w.paid(number)


def test_b_quote_is_20_percent_dearer():
    """The sentences and the README: a percentage is taken once, of the whole amount. On a Saturday both 27.50 + 20 % and 25.00 + 30 % are fair."""
    w = world()
    assert "30.00" in w.ok("quote", "S001", "--adults", 2, "--flex").split()
    assert {"33.00", "32.50"} & set(w.ok("quote", "S003", "--adults", 2, "--flex").split())
    assert "22.50" in w.ok("quote", "S001", "--adults", 1, "--children", 1, "--flex").split()


def test_b_late_cancelling_gives_all_but_the_20_percent():
    """The sentences. An ordinary ticket beside it gets nothing that late, by the README."""
    w = flexible()
    ordinary = w.book("S001", "Bo Lund", 2)
    assert given_back(w, "B0001", "cancel", "B0001", now=NIGHT_BEFORE) == 2500
    assert given_back(w, ordinary, "cancel", ordinary, now=NIGHT_BEFORE) == 0


def test_b_early_cancelling_keeps_the_20_percent_too():
    """The sentences: everything but those 20 percent, whenever they cancel."""
    assert given_back(flexible(), "B0001", "cancel", "B0001", now="04-03 11:00") == 2500


def test_b_everything_back_when_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back. The sentences speak of a customer who cancels."""
    assert given_back(flexible(), "B0001", "sailing", "cancel", "S001", now="04-03 11:00") == 3000


def test_b_half_an_hour_counts_to_the_time_the_boat_leaves():
    """The sentences say "before the boat leaves", and in the README that is the time that a delay moves."""
    w = flexible()
    w.ok("sailing", "delay", "S001", 180, now="05-01 08:00")
    assert given_back(w, "B0001", "cancel", "B0001", now="05-01 11:00") == 2500


def test_b_nothing_back_in_the_last_half_hour():
    """The sentences: up to 30 minutes before the boat leaves. After that the usual rule holds, which gives nothing."""
    assert given_back(flexible(), "B0001", "cancel", "B0001", now="05-01 09:40") == 0


def test_b_stays_flexible_when_moved():
    """The sentences, and the README: today's fare of the new sailing holds, here 40.00 and 20 percent."""
    w = flexible()
    w.ok("change", "B0001", "S004", now="04-03 11:00")
    assert w.cash("04-03")["taken"] == "18.00"
    assert w.paid("B0001") == 4800
    assert given_back(w, "B0001", "cancel", "B0001", now="05-04 22:00") == 4000


def test_b_flexible_from_the_waiting_list():
    """The sentences: `--flex` on `book` makes the ticket flexible, also when the party has to wait first."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--flex", "--wait")
    w.ok("cancel", eva)
    ada = next(b["id"] for b in w.read("bookings") if b["name"] == "Ada Holm")
    assert w.shown(ada, "Paid").split()[0] == "30.00"
    assert given_back(w, ada, "cancel", ada, now=NIGHT_BEFORE) == 2500


def test_b_flexible_after_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again."""
    w = flexible()
    w.ok("export", w.top / "out.csv")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv")
    assert new.shown("B0001", "Fare").split()[0] == "30.00"
    assert given_back(new, "B0001", "cancel", "B0001", now=NIGHT_BEFORE) == 2500


def test_b_show_has_the_right_refund():
    """The sentences: `show` says what the customer would get back by cancelling now."""
    assert flexible().shown("B0001", "Refund", now="04-03 11:00").split()[0] == "25.00"


def test_d_later_fares_change_nothing():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w = flexible()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    assert given_back(w, "B0001", "cancel", "B0001", now=NIGHT_BEFORE) == 2500
