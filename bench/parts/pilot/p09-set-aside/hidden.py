import re

from world import world

CLEO = ("S001", "Cleo Strand", 2, 0, 0, None, "--block", "tidewater")
OVER = "04-21 11:00"  # the block has ended the evening before


def block(w, sailing="S001", seats=6):
    w.ok("block", sailing, "--seats", seats, "--name", "tidewater", "--until", "2031-04-20 18:00")


def set_aside():
    """Ada has 4 of the 10 seats on S001, and the other 6 are set aside for tidewater."""
    w = world()
    w.book("S001", "Ada Holm", 4)
    block(w)
    return w


def with_cleo():
    """As before, and Cleo has 2 of the 6 seats of tidewater."""
    w = set_aside()
    return w, w.book(*CLEO)


def seats_shown(w):
    return int(re.search(r"(\d+) seats", w.line("S001", "sailing", "list")).group(1))


def of_block(w, adults, name="Finn Dahl"):
    """The arguments of a booking on the seats of tidewater."""
    return w.booking("S001", name, adults, 0, 0, None, "--block", "tidewater")


def test_b_seats_are_kept_from_others():
    """The sentences: only a booking with --block gets those seats. The README: `sailing list` shows the free ones."""
    w = set_aside()
    w.refused(*w.booking("S001", "Bo Lund"))
    assert seats_shown(w) == 0
    w = world()
    block(w)
    assert seats_shown(w) == 4


def test_b_block_has_only_its_own_seats():
    """The sentences: six seats are set aside, so four are left after a party of two."""
    w, _ = with_cleo()
    w.refused(*of_block(w, 5))
    w.ok(*of_block(w, 4))


def test_b_cancelled_seats_are_the_agencys_again():
    """The sentences: when such a booking is cancelled, its seats are the agency's again."""
    w, cleo = with_cleo()
    w.ok("cancel", cleo, now="04-10 11:00")
    w.refused(*w.booking("S001", "Bo Lund"), now="04-10 12:00")
    w.ok(*of_block(w, 6), now="04-10 12:00")


def test_d_agencys_seats_are_not_free_for_the_list():
    """ADR-0004, the README and the sentences: the list has a claim to every free place, and seats that are set aside aren't free, also not after a cancellation."""
    w = set_aside()
    cleo = w.book("S001", "Cleo Strand", 3, 0, 0, None, "--block", "tidewater")
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("cancel", cleo, now="04-10 11:00")
    assert w.line("Bo Lund", "wait", "list", "S001", now="04-10 12:00")
    assert not w.line("Bo Lund", "bookings", now="04-10 12:00")


def test_b_seats_of_a_moved_booking_are_the_agencys_again():
    """The sentences: when such a booking is moved away, its seats are the agency's again."""
    w, cleo = with_cleo()
    w.ok("change", cleo, "S002", now="04-10 11:00")
    w.refused(*w.booking("S001", "Bo Lund"), now="04-10 12:00")
    w.ok(*of_block(w, 6), now="04-10 12:00")


def test_d_end_is_line_time():
    """ADR-0002 and the README: every time you type is line time, so the block ends at 18:00 line time."""
    w = set_aside()
    w.refused(*w.booking("S001", "Bo Lund"), now="04-20 17:30")
    w.book("S001", "Bo Lund", now="04-20 18:30")


def test_b_what_is_left_is_free_at_the_end():
    """The sentences: what is left at the end is free for everybody. Seats that were booked from the block aren't left."""
    w, _ = with_cleo()
    w.refused(*w.booking("S001", "Bo Lund", 5), now=OVER)
    w.book("S001", "Bo Lund", 4, now=OVER)


def test_d_what_is_left_belongs_to_the_list():
    """ADR-0004 and the README: once the seats are free they belong to whoever waits first, and to nobody else, however small the party."""
    w, cleo = with_cleo()
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.refused(*w.booking("S001", "Dan Berg"), now=OVER)
    w.ok("cancel", cleo, now=OVER)
    assert w.line("Bo Lund", "bookings", "--sailing", "S001", now=OVER)


def test_d_no_block_past_the_waiting_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list, so an agency can't have it either."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.refused("block", "S001", "--seats", 1, "--name", "tidewater", "--until", "2031-04-20 18:00")


def test_b_no_block_larger_than_the_boat():
    """The README: there are never more people than seats, so no more than that can be set aside."""
    w = world()
    w.refused("block", "S001", "--seats", 11, "--name", "tidewater", "--until", "2031-04-20 18:00", codes=(1, 2))


def test_b_block_does_not_lengthen_the_deck():
    """The README: there is never more on the deck than its length. Only seats are set aside."""
    w = world()
    w.add("BRN-ULS", "05-06 10:00", 10, "5")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    block(w, "S005", 3)
    w.refused(*w.booking("S005", "Cleo Strand", 1, 0, 0, "car:4.5", "--block", "tidewater"))


def test_b_block_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so also which of them have seats of the agency."""
    w, _ = with_cleo()
    w.ok("export", w.top / "out.csv")
    new = w.all_but_bookings()
    new.ok("import", w.top / "out.csv")
    new.refused(*new.booking("S001", "Bo Lund"))
    new.ok(*of_block(new, 4))
    new.refused(*of_block(new, 1, "Gil Aune"))


def test_b_cancelled_sailing_refunds_as_always():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w, _ = with_cleo()
    w.ok("sailing", "cancel", "S001", now="04-30 20:00")
    assert w.cash("04-30")["paid back"] == "-75.00"
