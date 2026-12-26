import re

from world import world


def found(w, text):
    """The numbers of the bookings that `find` prints, in its order."""
    return list(dict.fromkeys(re.findall(r"B\d{4}", w.ok("find", text))))


def test_b_finds_name_and_contact():
    """The sentence: the text may be in the name or in the contact."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.book("S002", "Bo Lund", 1, contact="bo@holmby.test")
    w.book("S001", "Cleo Strand", 1)
    assert set(found(w, "holm")) == {"B0001", "B0002"}


def test_b_ignores_case():
    """The sentence writes `holm` for people called Holm, so case doesn't matter, whichever side has the capitals."""
    w = world()
    w.book("S001", "Ada Holm")
    w.book("S001", "Per Østby")
    assert found(w, "holm") == ["B0001"]
    assert found(w, "HOLM") == ["B0001"]
    assert found(w, "ØSTBY") == ["B0002"]


def test_b_goes_by_number():
    """README: everything but sailings and manifests is listed by number. An import may have put them into the file in another order."""
    w = world()
    file = w.top / "bookings.csv"
    numbers = [f"B{n:04}" for n in (3, 11, 1, 10, 2, 9, 4, 8, 5, 7, 6)]
    file.write_text("id,sailing,name,contact,adults\n" + "".join(f"{n},S004,Ada Holm,ada@example.test,1\n" for n in numbers), encoding="utf-8")
    w.ok("import", file)
    assert found(w, "ada@example") == sorted(numbers)


def test_b_changes_nothing():
    """The sentence only asks for a list, so the data and the journal stay as they are."""
    w = world()
    w.book("S001", "Ada Holm")
    before = w.snapshot()
    w.ok("find", "holm")
    assert w.snapshot() == before
