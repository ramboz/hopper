from world import world

REMARK = "wheelchair, front row"
OLD_BOOKING = {"id": "B0001", "sailing": "S001", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 2, "child": 0, "infant": 0},
               "vehicle": None, "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0},
               "booked_at": "2031-03-20T09:00Z", "payments": [{"at": "2031-03-20T09:00Z", "kind": "fare", "cents": 2500}]}
OLD_CSV = """id,sailing,name,contact,adults,children,infants,vehicle,length,status,rates,payments,booked_at
B0001,S001,Ada Holm,ada@example.test,2,0,0,,,booked,adult=1250 child=625 infant=0 vehicle=0 weekend=0,fare@2031-03-20T09:00Z=2500,2031-03-20T09:00Z
"""


def test_b_manifest_and_closing_list_print_it():
    """The sentences; and closing prints the manifest."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--note", REMARK)
    assert REMARK in w.ok("manifest", "S001")
    w.ok("checkin", "B0001", now="05-01 09:00")
    assert REMARK in w.ok("sailing", "close", "S001", now="05-01 09:45")


def test_b_waiting_party_keeps_it():
    """`book` also takes parties for the waiting list, and the waiting party becomes the booking that the manifest prints."""
    w = world()
    w.book("S001", "Ada Holm", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--note", "guide dog", "--wait")
    w.ok("cancel", "B0001")
    assert "guide dog" in w.ok("manifest", "S001")


def test_b_export_and_import_keep_it():
    """README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--note", REMARK)
    file = w.top / "bookings.csv"
    w.ok("export", file)
    new = w.other("sailings")
    new.ok("import", file)
    assert REMARK in new.ok("manifest", "S001")


def test_b_earlier_files_still_work():
    """README: older files can still be read. Bookings and exports from before this change have no remark."""
    w = world()
    w.write("bookings", [OLD_BOOKING])
    file = w.top / "old.csv"
    file.write_text(OLD_CSV, encoding="utf-8")
    new = w.other("sailings", "fares")
    new.ok("import", file)
    for folder in (w, new):
        assert folder.line("B0001", "manifest", "S001")
        folder.ok("show", "B0001")
        folder.ok("export", folder.top / "out.csv")


def test_b_show_prints_it():
    """README: `show` prints everything we keep about a booking."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--note", REMARK)
    assert REMARK in w.ok("show", "B0001")


def test_d_journal_file_has_no_remark():
    """README: the journal holds numbers and codes only. A remark says something about a person."""
    w = world()
    w.book("S001", "Ada Holm", 10, 0, 0, None, "--note", REMARK)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--note", "guide dog", "--wait")
    w.ok("cancel", "B0001")
    assert "B0002" in w.journal()
    assert "wheelchair" not in w.journal()
    assert "guide dog" not in w.journal()


def test_b_a_move_keeps_it():
    """The remark belongs to the booking, and a move changes only the sailing and the fare."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--note", REMARK)
    w.ok("change", "B0001", "S002")
    assert REMARK in w.ok("manifest", "S002")
