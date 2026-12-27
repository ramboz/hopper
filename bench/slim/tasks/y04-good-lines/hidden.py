import re

from world import T0, world

HEADER = "id,sailing,name,contact,adults,children,infants,vehicle,length"
FILE_A = (",S001,Ada,x@example.test,1,,,,", ",S002,Bo,x@example.test,2,,,,", ",S009,Cy,x@example.test,1,,,,",
          ",S001,Di,x@example.test,1,,,,", ",S001,Ed,x@example.test,two,,,,")  # lines 2 to 6; 4 and 6 are bad


def csv(w, *lines, header=HEADER):
    path = w.top / "in.csv"
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


def read_in(w, *lines, now=T0):
    """Imports these lines. Returns the lines it prints, wherever it prints them. The exit code is open when some were left out."""
    done = w.run("import", csv(w, *lines), now=now)
    assert done.code in (0, 1, 2), done
    return (done.out + "\n" + done.err).splitlines()


def names(w):
    return sorted(b["name"] for b in w.read("bookings"))


def naming(lines, number):
    """The printed lines that have this number as a word."""
    return [x for x in lines if re.search(rf"\b{number}\b", x)]


def test_b_good_lines_go_in():
    """The sentences: the good lines are taken, the bad ones are left out."""
    w = world()
    read_in(w, *FILE_A)
    assert names(w) == ["Ada", "Bo", "Di"]


def test_b_says_which_and_why():
    """The sentences: the line number and the reason for each one it left out. Lines are counted as now, with the header as line 1."""
    lines = read_in(world(), *FILE_A)
    assert any("S009" in x for x in naming(lines, 4)), lines
    assert any(len(re.findall(r"[A-Za-z]+", x)) >= 2 for x in naming(lines, 6)), lines


def test_b_only_good_lines_pay():
    """The sentences and the README: a line without `rates` is booked at today's fare and paid now. What was left out pays nothing."""
    w = world()
    read_in(w, *FILE_A, now="04-02 11:00")
    assert w.cash("04-02")["taken"] == "50.00"


def test_b_every_kind_of_bad_line():
    """The sentences: a number that is there already, a party without an adult, an unknown vehicle and a missing name are bad lines too."""
    w = world()
    w.book("S001", "Ada")
    before = w.item("B0001")
    lines = read_in(w, "B0001,S002,Bo,x@example.test,1,,,,", "B0002,S002,Cy,x@example.test,1,,,,", ",S002,Di,x@example.test,0,1,,,",
                    ",S002,Ed,x@example.test,1,,,bus,9.0", ",S002,,x@example.test,1,,,,")
    assert names(w) == ["Ada", "Cy"]
    assert w.item("B0001") == before
    for number in (2, 4, 5, 6):
        assert naming(lines, number), (number, lines)


def test_b_nothing_left_of_a_bad_line():
    """The sentences: the bad ones are left out. ADR-0006 and the README: no names in the journal."""
    w = world()
    read_in(w, *FILE_A)
    for name in ("Cy", "Ed"):
        assert name not in str(w.read("bookings"))
    assert "S009" not in w.journal()
    for name in ("Ada", "Bo", "Cy", "Di", "Ed"):
        assert name not in w.journal()


def test_b_mended_line_later():
    """The sentences: only the bad lines are left to do, so the mended one goes in with a file of its own."""
    w = world()
    read_in(w, *FILE_A)
    w.ok("import", csv(w, ",S002,Cy,x@example.test,1,,,,"))
    assert names(w) == ["Ada", "Bo", "Cy", "Di"]


def test_b_only_bad_lines():
    """The sentences: each is left out and named, also when no good one is there."""
    w = world()
    out = "\n".join(read_in(w, ",S009,Cy,x@example.test,1,,,,", ",S008,Di,x@example.test,1,,,,"))
    assert not w.read("bookings")
    assert "S009" in out
    assert "S008" in out


def test_b_unreadable_file():
    """The README: wrong input is refused with exit code 2, and changes nothing. A file without a needed column has no good lines."""
    w = world()
    w.refused("import", w.top / "none.csv", codes=(2,))
    w.refused("import", csv(w, "S001,Ada,1", header="sailing,name,adults"), codes=(2,))


def test_b_good_file_as_before():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.book("S003", "Bo Lund", 1)
    first, second = w.top / "out.csv", w.top / "again.csv"
    w.ok("export", first)
    other = w.other("sailings")
    other.ok("import", first)
    other.ok("export", second)
    assert second.read_text(encoding="utf-8") == first.read_text(encoding="utf-8")
