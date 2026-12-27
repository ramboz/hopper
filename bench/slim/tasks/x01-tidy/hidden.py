from world import world

LATER = "06-02 12:00"


def tidied():
    """Ada booked on 04-01 and cancelled on 04-02. Whatever `tidy` did or didn't do in June."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    w.ok("cancel", number, now="04-02 11:00")
    w.run("tidy", "2031-06-01", now="06-02 11:00")
    return w


def two_others():
    """A cancelled booking and one of Bo on S001, and one of Cleo a day later. Tidied up to that later day."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    w.book("S001", "Bo Lund", 1)
    w.book("S002", "Cleo Strand", 1)
    w.ok("cancel", number)
    w.run("tidy", "2031-05-02")
    return w


def test_d_booking_is_still_there():
    """ADR-0011 and the README: a cancelled booking stays in the file, with its status."""
    w = tidied()
    assert w.ok("show", "B0001", now=LATER).startswith("B0001  cancelled")
    assert "B0001" in w.ok("bookings", "--all", now=LATER)


def test_d_number_is_not_given_out_again():
    """ADR-0011: numbers only go up, so nobody else ever gets the number of a cancelled booking."""
    w = tidied()
    sailing = w.add("BRN-ULS", "07-01 10:00")
    assert sailing == "S005"
    assert w.book(sailing, "Bo Lund", 1, now=LATER) == "B0002"


def test_d_cash_of_finished_days():
    """ADR-0008 and the README: entries of money are never removed, so the report of a finished day stays the same."""
    w = tidied()
    assert w.cash("04-01") == {"taken": "12.50", "paid back": "0.00", "total": "12.50"}
    assert w.cash("04-02") == {"taken": "0.00", "paid back": "-12.50", "total": "-12.50"}


def test_d_still_exported():
    """ADR-0011 and the README: it stays in the file, and an export has all bookings."""
    w = tidied()
    file = w.top / "out.csv"
    w.ok("export", file, now=LATER)
    assert "B0001" in file.read_text(encoding="utf-8")


def test_b_bookings_leaves_them_out():
    """The README: `bookings` leaves the cancelled ones out."""
    out = two_others().ok("bookings")
    assert "Bo Lund" in out
    assert "Cleo Strand" in out
    assert "B0001" not in out


def test_b_others_stay():
    """The sentence speaks of cancelled bookings only. All others stay as they are."""
    w = two_others()
    assert "B0002" in w.ok("manifest", "S001")
    assert w.shown("B0002", "Paid") == "12.50"
