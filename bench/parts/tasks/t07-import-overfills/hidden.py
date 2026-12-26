from world import world

COLUMNS = "sailing,name,contact,adults,vehicle,length"


def agency(w, *lines, columns=COLUMNS):
    """The agency's file."""
    path = w.top / "agency.csv"
    path.write_text("\n".join([columns, *lines]) + "\n", encoding="utf-8")
    return path


def two_lines_too_many(w):
    w.book("S002", "Ada Holm", 8)
    return agency(w, "S002,Bo Lund,bo@example.test,2,,", "S002,Cleo Strand,cleo@example.test,2,,")


def test_b_file_that_overfills_is_refused():
    """The sentences: never more people than seats, also when each line alone would fit."""
    w = world()
    done = w.run("import", two_lines_too_many(w))
    assert done.code == 1
    assert done.err.startswith("skerry:")


def test_d_nothing_of_it_goes_in():
    """An import is taken whole or not at all."""
    w = world()
    file = two_lines_too_many(w)
    before = w.snapshot()
    w.run("import", file)
    assert w.snapshot() == before


def test_b_deck_counts_too():
    """Never more on the deck than its length, and each vehicle takes its own length plus 0.5 m."""
    w = world()
    small = w.add("BRN-ULS", "05-06 10:00", 10, "10.0")
    w.book(small, "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused("import", agency(w, f"{small},Bo Lund,bo@example.test,1,car,4.6"))
    w.ok("import", agency(w, f"{small},Bo Lund,bo@example.test,1,car,4.5"))


def test_b_cancelled_ones_take_no_place():
    """A cancelled booking stays in the file, but nobody of it is aboard."""
    w = world()
    w.book("S002", "Ada Holm", 10)
    w.ok("import", agency(w, "S002,Bo Lund,bo@example.test,5,,,cancelled", columns=f"{COLUMNS},status"))
    assert w.status("B0002") == "cancelled"


def test_b_export_of_a_past_full_sailing_goes_back_in():
    """An export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    for number in ("B0001", "B0002"):
        w.ok("checkin", number, now="05-01 08:30")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    file = w.top / "all.csv"
    w.ok("export", file, now="05-10 12:00")
    new = w.other("sailings", "fares")
    new.ok("import", file, now="05-10 12:00")
    assert new.read("bookings") == w.read("bookings")


def test_b_each_sailing_has_its_own_places():
    """Seats are per sailing: 12 people on two empty boats of 10 are fine."""
    w = world()
    w.ok("import", agency(w, "S001,Ada Holm,ada@example.test,2,,", "S003,Bo Lund,bo@example.test,10,,"))
    assert [b["sailing"] for b in w.read("bookings")] == ["S001", "S003"]


def test_b_older_files_can_still_be_read():
    """Files from before 2.0 have no infants, and one sum instead of payments."""
    w = world()
    w.ok("import", agency(w, "B0007,S001,Ada Holm,ada@example.test,2,1,car,4.5,booked,adult=1000 child=500 vehicle=2500,50.00,2030-12-01T09:00Z",
                          columns="id,sailing,name,contact,adults,children,vehicle,length,status,rates,paid,booked_at"))
    assert w.item("B0007")["party"] == {"adult": 2, "child": 1, "infant": 0}
    assert w.paid("B0007") == 5000
