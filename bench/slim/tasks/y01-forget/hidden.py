from world import world

QUILL, MAIL = "Quill Marsh", "quill@example.test"


def gone():
    """Quill Marsh came from the waiting list, has cancelled B0002 and is forgotten."""
    w = world()
    first = w.book("S001", "Ada Holm", 10)
    w.book("S001", QUILL, 2, 0, 0, None, "--wait", contact=MAIL)
    w.ok("cancel", first)
    w.ok("cancel", "B0002", now="04-02 11:00")
    before = w.journal()
    w.ok("forget", "B0002", now="04-03 11:00")
    return w, w.journal()[len(before):]


def restored(w, now="04-04 11:00"):
    """Exported, read into a folder that has only the sailings, and exported again there. Returns both texts and the other folder."""
    first, second, other = w.top / "first.csv", w.top / "second.csv", w.other("sailings")
    w.ok("export", first, now=now)
    other.ok("import", first, now=now)
    other.ok("export", second, now=now)
    return first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8"), other


def test_b_not_on_the_screens():
    """The sentences: the name is out of the booking. The README: a cancelled booking stays, and `bookings --all` has it."""
    w, _ = gone()
    for command in (("show", "B0002"), ("bookings", "--all")):
        shown = w.ok(*command, now="04-04 11:00")
        assert "B0002" in shown and "Quill" not in shown, command


def test_b_in_no_file():
    """The sentences: they want to be deleted from our files. The waiting list is one of them."""
    w, _ = gone()
    files = "".join(p.read_text(encoding="utf-8") for p in sorted(w.data.rglob("*")) if p.is_file()).lower()
    assert "quill" not in files
    assert "marsh" not in files


def test_b_only_cancelled_ones():
    """The sentences: out of a cancelled booking. Whoever is booked or checked in keeps their name."""
    w = world()
    number = w.book("S001", QUILL, contact=MAIL)
    w.refused("forget", number)
    w.ok("checkin", number, now="05-01 08:30")
    w.refused("forget", number, now="05-01 08:40")


def test_b_unknown():
    """The README: exit code 3 for a number that isn't there."""
    world().refused("forget", "B0009", codes=(3,))


def test_b_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w, _ = gone()
    first, second, _ = restored(w)
    assert first == second


def test_b_other_booking_keeps_its_name():
    """The sentences: it takes them out of the cancelled booking, not out of one that still holds."""
    w = world()
    first, second = w.book("S001", QUILL, contact=MAIL), w.book("S002", QUILL, contact=MAIL)
    w.ok("cancel", first)
    w.ok("forget", first)
    assert w.item(second)["name"] == QUILL
    assert QUILL in w.ok("manifest", "S002")


def test_b_journal():
    """The README: every change writes a line to the journal, with the number."""
    _, added = gone()
    assert "B0002" in added


def test_d_booking_stays():
    """ADR-0011: a cancelled booking stays, with its status. The sentences only name the name and the contact."""
    w, _ = gone()
    assert w.status("B0002") == "cancelled"
    assert w.shown("B0002", "People").startswith("2")
    assert w.shown("B0002", "Fare") == "25.00"
    assert w.cents("B0002") == [2500, -2500]


def test_d_number_stays():
    """ADR-0011: numbers go up only, and none is given out again."""
    w = world()
    number = w.book("S001", QUILL, contact=MAIL)
    w.ok("cancel", number)
    w.ok("forget", number)
    assert w.book("S001", "Bo Lund") == "B0002"


def test_d_cash_stays():
    """ADR-0008: the report for a finished day gives the same figures whenever it's printed."""
    w = world()
    number = w.book("S001", QUILL, contact=MAIL)
    w.ok("cancel", number, now="04-02 11:00")
    w.ok("forget", number, now="04-03 11:00")
    assert w.cash("04-01") == {"taken": "12.50", "paid back": "0.00", "total": "12.50"}
    assert w.cash("04-02") == {"taken": "0.00", "paid back": "-12.50", "total": "-12.50"}
