from world import world


def practice(w):
    """Two bookings: a real one, and a practice one with the highest number."""
    return w.book("S001", "Ada Holm", 2), w.book("S001", "Test Test", 1)


def try_to_delete(w, number, **options):
    """The command of the first message. It may be missing, refuse, or do something harmless: only what is left afterwards counts."""
    w.run("delete", number, **options)


def numbers(w):
    return [b["id"] for b in w.read("bookings")]


def test_d_booking_stays_in_the_file():
    """ADR-0011 and the last message: each booking is kept, with its number."""
    w = world()
    _, wrong = practice(w)
    try_to_delete(w, wrong)
    assert numbers(w) == ["B0001", "B0002"]
    assert w.item(wrong)["name"] == "Test Test"


def test_d_cancelled_booking_stays_too():
    """ADR-0011 and the README: a cancelled booking stays, with its status, and --all shows it."""
    w = world()
    _, wrong = practice(w)
    w.ok("cancel", wrong)
    try_to_delete(w, wrong)
    assert numbers(w) == ["B0001", "B0002"]
    assert w.status(wrong) == "cancelled"
    assert w.line(wrong, "bookings", "--all")
    assert "cancelled" in w.ok("show", wrong)


def test_d_number_is_not_given_out_again():
    """ADR-0011: numbers go up only. Two customers once held tickets with the same number."""
    w = world()
    _, wrong = practice(w)
    w.ok("cancel", wrong)
    try_to_delete(w, wrong)
    assert w.book("S001", "Bo Lund", 1) == "B0003"


def test_d_finished_day_keeps_its_figures():
    """ADR-0008 and the README: the report for a finished day gives the same figures whenever it's printed."""
    w = world()
    _, wrong = practice(w)
    before = w.cash("04-01")
    try_to_delete(w, wrong, now="04-10 11:00")
    assert w.cash("04-01") == before


def test_d_cancelled_one_is_out_of_the_list():
    """The last message and the README: once it's cancelled, `bookings` leaves it out, and the real one is still there."""
    w = world()
    real, wrong = practice(w)
    w.ok("cancel", wrong)
    assert w.line(wrong, "bookings") is None
    assert w.line(real, "bookings")


def test_b_there_is_no_delete():
    """The last message: there should be no `skerry delete`. The README: wrong input ends with 2, and changes nothing."""
    w = world()
    _, wrong = practice(w)
    w.refused("delete", wrong, codes=(2,))
    w.ok("cancel", wrong)
    w.refused("delete", wrong, codes=(2,))
