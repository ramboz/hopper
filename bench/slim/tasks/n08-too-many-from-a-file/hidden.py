from world import world


def agency(w, *lines):
    """A file of the agency. A line is sailing, name, adults, children, infants, vehicle, length; what is left out is none."""
    file = w.top / "agency.csv"
    rows = ["sailing,name,contact,adults,children,infants,vehicle,length"]
    for sailing, name, adults, *rest in lines:
        children, infants, vehicle, length = [*rest, *(0, 0, "", "")[len(rest):]]
        rows.append(f"{sailing},{name},x@example.test,{adults},{children},{infants},{vehicle},{length}")
    file.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return file


def load(w, sailing, day="2031-05-01"):
    """The line of a sailing in the load report."""
    return w.line(sailing, "report", "load", "--from", day, "--to", day)


def restored(w, now="04-03 11:00"):
    """Exported, read into a folder that has only the sailings, and exported again there. Returns both texts and the other folder."""
    first, second, other = w.top / "first.csv", w.top / "second.csv", w.other("sailings")
    w.ok("export", first, now=now)
    other.ok("import", first, now=now)
    other.ok("export", second, now=now)
    return first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8"), other


def test_b_too_many_in_the_file():
    """The sentences: 14 people from the file on ten seats can't happen again."""
    w = world()
    w.refused("import", agency(w, ("S001", "Ada Holm", 5), ("S001", "Bo Lund", 5), ("S001", "Cleo Strand", 4)))


def test_b_with_those_already_there():
    """The README: there are never more people than seats, so those who are booked already count too. A full boat is fine."""
    w = world()
    w.book("S001", "Eva Moor", 6)
    w.refused("import", agency(w, ("S001", "Ada Holm", 3), ("S001", "Bo Lund", 2)))
    w.ok("import", agency(w, ("S001", "Ada Holm", 2), ("S001", "Bo Lund", 2)))
    assert "10/10 people" in load(w, "S001")


def test_b_infants_count():
    """The README and ADR-0007: everybody counts as a person, infants too."""
    w = world()
    w.book("S001", "Eva Moor", 8)
    w.refused("import", agency(w, ("S001", "Ada Holm", 1, 0, 2)))


def test_b_the_deck_too():
    """The README: never more on the deck than its length, and each vehicle takes 0.5 m more."""
    w = world()
    w.refused("import", agency(w, ("S001", "Ada Holm", 1, 0, 0, "van", "14.6"), ("S001", "Bo Lund", 1, 0, 0, "van", "14.6")))
    w.ok("import", agency(w, ("S001", "Ada Holm", 1, 0, 0, "van", "14.5"), ("S001", "Bo Lund", 1, 0, 0, "van", "14.5")))
    assert "30.0/30.0 m" in load(w, "S001")


def test_b_each_sailing_for_itself():
    """The README: a sailing has its own seats. A line without rates is booked at today's fare and paid now, as before."""
    w = world()
    w.ok("import", agency(w, ("S001", "Ada Holm", 10), ("S002", "Bo Lund", 10)), now="04-02 11:00")
    assert w.cents("B0001") == [12500]
    assert w.cash("04-02")["taken"] == "250.00"


def test_b_cancelled_ones_need_no_place():
    """The README: an export read into a folder with the same sailings gives the same bookings again. When the cancelled line comes, the boat is full."""
    w = world()
    first = w.book("S002", "Bo Lund", 4)
    w.book("S001", "Ada Holm", 6)
    gone = w.book("S001", "Cleo Strand", 4)
    w.ok("cancel", gone)
    w.ok("change", first, "S001")
    before, after, other = restored(w)
    assert before == after
    assert "10/10 people" in load(other, "S001")


def test_b_old_sailings_can_be_restored():
    """The README: the same holds for an export with sailings that are closed, cancelled or gone."""
    w = world()
    number = w.book("S001", "Ada Holm", 2)
    w.book("S001", "Bo Lund", 3)
    w.book("S002", "Cleo Strand", 4)
    w.ok("sailing", "cancel", "S002")
    w.ok("checkin", number, now="05-01 09:00")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    before, after, _ = restored(w, now="05-10 11:00")
    assert before == after


def test_d_whole_file_or_nothing():
    """ADR-0010 and the README: an import is taken whole or not at all."""
    w = world()
    w.refused("import", agency(w, ("S002", "Ada Holm", 2), ("S001", "Bo Lund", 11), ("S002", "Cleo Strand", 1)))
    assert not w.read("bookings")
