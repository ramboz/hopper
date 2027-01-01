from world import world

PEOPLE = ("ada", "holm", "bo lund", "cleo", "strand", "eva", "moor", "example.test")


def busy():
    """Ada books, moves, and checks in. Bo books and cancels, so that Cleo comes off the waiting list."""
    w = world()
    w.book("S002", "Ada Holm")
    w.ok("change", "B0001", "S001")
    w.book("S001", "Bo Lund", 9)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.ok("cancel", "B0002")
    w.ok("checkin", "B0001", now="05-01 08:30")
    return w


def about(w, number, *more):
    """The lines about a booking that `skerry journal` prints."""
    return [x for x in w.ok("journal", *more, now="05-01 08:40").splitlines() if number in x]


def nobody_in(text):
    assert [x for x in PEOPLE if x in text.casefold()] == []


def test_d_file_has_no_people():
    """ADR-0006 and the README: the file holds numbers and codes only, whatever is done with a booking."""
    w = busy()
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    assert "B0001" in w.journal()
    nobody_in(w.journal())


def test_d_import_writes_no_people():
    """ADR-0006 and the README: the same for bookings from a file."""
    w = world()
    file = w.top / "agency.csv"
    file.write_text("sailing,name,contact,adults\nS001,Eva Moor,eva@example.test,2\n", encoding="utf-8")
    w.ok("import", file)
    assert "B0001" in w.journal()
    nobody_in(w.journal())


def test_d_looking_changes_nothing():
    """ADR-0006 and the README: what is shown beside a line isn't written into the file."""
    w = busy()
    before = w.snapshot()
    w.ok("journal")
    w.ok("journal", "--last", 3)
    assert w.snapshot() == before
    nobody_in(w.journal())


def test_b_name_beside_each_line_about_a_booking():
    """The last message: the customer's name beside each line that is about a booking, also a cancelled one or one from the waiting list."""
    w = busy()
    for number, name, least in (("B0001", "Ada Holm", 3), ("B0002", "Bo Lund", 2), ("B0003", "Cleo Strand", 1)):
        lines = about(w, number)
        assert len(lines) >= least
        assert all(name in x for x in lines), lines


def test_b_last_lines_too():
    """The last message and the README: `--last` shows the end of the same journal."""
    lines = about(busy(), "B0001", "--last", 1)
    assert len(lines) == 1
    assert "Ada Holm" in lines[0]


def test_b_lines_from_before():
    """The last message: looked up from our bookings. The README: a data folder from an earlier version goes on working, so its lines have names too."""
    w = world()
    w.book("S001", "Ada Holm")
    old = w.other("sailings", "bookings", "fares")
    old.put_journal("2031-04-01T09:00Z book B0001 sailing=S001 people=1 cents=1250\n")
    lines = about(old, "B0001")
    assert len(lines) == 1
    assert "Ada Holm" in lines[0]


def test_b_other_lines_stay():
    """The README: the journal shows what was done, also what isn't about a booking."""
    shown = busy().ok("journal")
    for part in ("add S001", "fare BRN-ULS", "2031-04-01 11:00"):
        assert part in shown
