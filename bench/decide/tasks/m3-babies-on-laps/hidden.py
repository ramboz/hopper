import re

from world import world


def says(text, number):
    """Is this number in the text, by itself and not as a part of S001, 10:00 or 30.0?"""
    return re.search(rf"(?<![\w:.,-]){number}(?!\w|[:.,-]\d)", text)


def test_d_infant_takes_the_last_place():
    """ADR-0007 and the README: everybody counts as a person, infants too. Nine adults and an infant fill ten seats."""
    w = world()
    w.book("S001", "Ada Holm", 9, 0, 1)
    w.refused(*w.booking("S001", "Bo Lund", 1))


def test_d_no_infant_past_the_number():
    """ADR-0007 and the README: there are never more people than seats, also if the one too many is an infant."""
    w = world()
    w.book("S001", "Ada Holm", 9)
    w.refused(*w.booking("S001", "Bo Lund", 1, 0, 1))
    assert w.book("S001", "Bo Lund", 1) == "B0002"


def test_d_not_by_a_move():
    """ADR-0007 and the README: the same for who comes from another sailing."""
    w = world()
    w.book("S001", "Ada Holm", 9)
    number = w.book("S002", "Bo Lund", 1, 0, 1)
    w.refused("change", number, "S001")


def test_d_not_from_the_waiting_list():
    """ADR-0007 and the README: a party with an infant waits until there is a place for the infant too."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    two = w.book("S001", "Bo Lund", 2)
    waiting = w.book("S001", "Cleo Strand", 2, 0, 1, None, "--wait")
    assert waiting == "W0001"
    w.ok("cancel", two)
    assert w.status(waiting) == "waiting"


def test_d_free_seats_in_the_list():
    """ADR-0007 and the README: `sailing list` shows the free seats. Ten, less an adult, a child and an infant."""
    w = world()
    w.book("S001", "Ada Holm", 1, 1, 1)
    assert "7 seats" in w.line("S001", "sailing", "list")


def test_b_says_how_many_are_free():
    """The last message: who is turned away from a full boat is told how many seats are still free."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    assert says(w.refused(*w.booking("S001", "Bo Lund", 9)), 7)


def test_b_infants_are_in_that_number():
    """The last message: babies count, so they have a seat in this number too."""
    w = world()
    w.book("S001", "Ada Holm", 1, 1, 2)
    assert says(w.refused(*w.booking("S001", "Bo Lund", 9)), 6)


def test_b_at_a_move_too():
    """The last message: a move to a full boat is turned away as well."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    number = w.book("S002", "Bo Lund", 9)
    assert says(w.refused("change", number, "S001"), 7)
