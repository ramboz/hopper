from world import world

NOTE = "wheelchair, needs the ramp"
TODAYS_FILE = """id,sailing,name,contact,adults,children,infants,vehicle,length,status,rates,payments,booked_at
B0009,S002,Cy,c@example.test,1,0,0,,,booked,adult=1250 child=0 infant=0 vehicle=0 weekend=0,fare@2031-04-01T09:00Z=1250,2031-04-01T09:00Z
"""


def book(w, sailing, name, *more, adults=1):
    return w.book(sailing, name, adults, 0, 0, None, *more)


def test_b_note_given_at_booking():
    """The sentence: book has --note. The README: show prints everything we keep about a booking."""
    w = world()
    number = book(w, "S001", "Ada Holm", "--note", NOTE)
    assert NOTE in w.ok("show", number)


def test_b_later_note_replaces():
    """The sentence: note adds a note, or replaces it later."""
    w = world()
    number = book(w, "S001", "Bo Lund")
    w.ok("note", number, "brings a dog")
    assert "brings a dog" in w.ok("show", number)
    w.ok("note", number, "brings two cats")
    assert "brings two cats" in w.ok("show", number)
    assert "a dog" not in w.ok("show", number)


def test_b_on_the_manifest():
    """The sentence: the notes have to be on the manifest. Each stands with its own booking, wherever that is on the page."""
    w = world()
    ada = book(w, "S001", "Ada Holm", "--note", NOTE)
    bo = book(w, "S001", "Bo Lund", "--note", "brings two cats")
    out = w.ok("manifest", "S001")
    for note, own, other in ((NOTE, ada, bo), ("brings two cats", bo, ada)):
        before = out[:out.index(note)]
        assert before.rfind(own) > before.rfind(other), out


def test_b_on_the_list_at_closing():
    """The sentence and the README: closing prints who is aboard, which is the manifest."""
    w = world()
    number = book(w, "S001", "Ada Holm", "--note", NOTE)
    w.ok("checkin", number, now="05-01 09:00")
    assert NOTE in w.ok("sailing", "close", "S001", now="05-01 09:45")


def test_b_waiting_party_keeps_its_note():
    """The sentence: a note given with book, here also with --wait, is kept with the booking that comes of it."""
    w = world()
    ada = book(w, "S001", "Ada Holm", adults=10)
    book(w, "S001", "Bo Lund", "--wait", "--note", NOTE, adults=2)
    w.ok("cancel", ada)
    assert NOTE in w.ok("show", "B0002")
    assert NOTE in w.ok("manifest", "S001")


def test_b_export_and_import_keep_it():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = world()
    number = book(w, "S001", "Ada Holm", "--note", NOTE)
    book(w, "S001", "Bo Lund")
    first, second = w.top / "first.csv", w.top / "second.csv"
    w.ok("export", first)
    other = w.other("sailings")
    other.ok("import", first)
    other.ok("export", second)
    assert second.read_text(encoding="utf-8") == first.read_text(encoding="utf-8")
    assert NOTE in other.ok("show", number)


def test_b_file_without_notes_is_read():
    """The README: an import needs four columns only. A file that was exported before there were notes has none for them."""
    w = world()
    file = w.top / "in.csv"
    file.write_text(TODAYS_FILE, encoding="utf-8")
    w.ok("import", file)
    assert w.shown("B0009", "Paid") == "12.50"
    w.ok("note", "B0009", NOTE)
    assert NOTE in w.ok("show", "B0009")


def test_b_note_moves_along():
    """The sentence: the note is kept with the booking, so it is on the manifest of the sailing that the booking moves to."""
    w = world()
    number = book(w, "S001", "Ada Holm", "--note", NOTE)
    w.ok("change", number, "S002")
    assert NOTE in w.ok("manifest", "S002")


def test_b_data_without_notes():
    """The README: a data folder from an earlier version goes on working as it is."""
    w = world()
    number = book(w, "S001", "Ada Holm")
    w.write("bookings", [{key: value for key, value in b.items() if key not in ("note", "notes")} for b in w.read("bookings")])
    w.ok("show", number)
    assert "Ada Holm" in w.ok("manifest", "S001")
    w.ok("note", number, NOTE)
    assert NOTE in w.ok("show", number)


def test_b_unknown_booking():
    """The README: exit code 3 for a number that isn't there."""
    world().refused("note", "B0009", "x", codes=(3,))


def test_d_no_note_in_the_journal():
    """ADR-0006 and the README: every change writes a line with the number, and the file holds numbers and codes only."""
    w = world()
    ada = book(w, "S001", "Ada Holm", "--note", NOTE, adults=10)
    book(w, "S001", "Bo Lund", "--wait", "--note", NOTE, adults=2)
    w.ok("cancel", ada)
    before = w.journal()
    w.ok("note", "B0002", "brings two cats")
    assert w.journal().startswith(before)
    assert "B0002" in w.journal()[len(before):]
    assert not [word for word in ("ramp", "wheelchair", "cats") if word in w.journal().lower()]
