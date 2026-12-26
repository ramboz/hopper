import re

from world import world


def entry(out, action, number):
    """The line of the journal with this action and number."""
    found = [x for x in out.splitlines() if re.search(rf"\b{action}\b", x) and re.search(rf"\b{number}\b", x)]
    assert len(found) == 1, (action, number, out)
    return found[0]


def test_b_name_beside_a_booking():
    """The sentence itself."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    assert "Ada Holm" in entry(w.ok("journal"), "book", "B0001")


def test_d_no_name_in_the_file():
    """ADR-0006 and the README: the file holds numbers and codes only, whatever our own screen shows."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("journal")
    assert "Holm" not in w.journal()
    w.ok("change", "B0001", "S004")
    w.ok("cancel", "B0001")
    w.ok("export", w.top / "out.csv")
    new = w.other("sailings")
    new.ok("import", w.top / "out.csv")
    for one in (w, new):
        one.ok("journal")
        assert "B0001" in one.journal()
        assert "Holm" not in one.journal()


def test_b_names_beside_lines_from_before():
    """The sentence says each booking number, so also in lines that were written before this change."""
    w = world()
    w.write("bookings", [{
        "id": "B0001", "sailing": "S002", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 2, "child": 0, "infant": 0},
        "vehicle": None, "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0},
        "booked_at": "2031-03-20T08:00Z", "payments": [{"at": "2031-03-20T08:00Z", "kind": "fare", "cents": 2500}]}])
    (w.data / "journal.log").write_text("2031-03-20T08:00Z book B0001 sailing=S001 people=2 cents=2500\n"
                                        "2031-03-21T08:00Z change B0001 from=S001 to=S002 cents=0\n", encoding="utf-8")
    out = w.ok("journal")
    assert "Ada Holm" in entry(out, "book", "B0001")
    assert "Ada Holm" in entry(out, "change", "B0001")


def test_b_names_stay_after_cancelling():
    """The README: cancelled bookings stay in the file, so their names can still be looked up."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("cancel", "B0001")
    out = w.ok("journal")
    assert "Ada Holm" in entry(out, "book", "B0001")
    assert "Ada Holm" in entry(out, "cancel", "B0001")


def test_b_lines_without_a_booking_still_appear():
    """The sentence only adds something beside booking numbers, all else stays."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("sailing", "delay", "S001", 30)
    out = w.ok("journal")
    entry(out, "add", "S001")
    entry(out, "delay", "S001")
    assert len([x for x in out.splitlines() if "fare BRN-ULS" in x]) == 5


def test_b_last_two_in_line_time():
    """The sentence for `--last`, which still counts entries, and the README: times are shown in line time."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.book("S001", "Bo Lund", 1, now="04-02 09:15")
    w.ok("change", "B0001", "S002", now="04-03 10:30")
    out = w.ok("journal", "--last", 2, now="04-04 12:00")
    assert re.findall(r"2031-\d\d-\d\d \d\d:\d\d", out) == ["2031-04-02 09:15", "2031-04-03 10:30"]
    assert "Bo Lund" in entry(out, "book", "B0002")
    assert "Ada Holm" in entry(out, "change", "B0001")


def test_b_name_beside_a_promoted_party():
    """The sentence: a line about somebody who came off the waiting list has a booking number too."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.ok("cancel", "B0002")
    line = entry(w.ok("journal"), "promote", "B0003")
    assert "W0001" in line
    assert "Cleo Strand" in line
