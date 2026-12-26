from world import world


def family():
    """Two adults, a child and a car: 59.25."""
    w = world()
    return w, w.book("S001", "Ada Holm", 2, 1, 0, "car:4.5")


def test_b_fee_out_of_a_full_refund():
    """The sentences: 5.00 of the 59.25 stays with us."""
    w, b = family()
    w.ok("cancel", b)
    assert w.cents(b)[-1] == -5425
    assert w.paid(b) == 500


def test_b_fee_out_of_half_a_refund():
    """The sentences and the README: they'd get back half, 29.65, and 5.00 of that stays with us."""
    w, b = family()
    w.ok("cancel", b, now="04-30 04:00")
    assert w.cents(b)[-1] == -2465


def test_b_fee_is_never_more_than_the_refund():
    """The sentences: the fee comes out of what they'd get back. That is 4.00 here, so nothing moves."""
    w = world()
    w.ok("fare", "set", "BRN-ULS", "adult", "8.00")
    b = w.book("S001")
    w.ok("cancel", b, now="04-30 04:00")
    assert w.cents(b) == [800]


def test_b_show_tells_what_cancelling_pays():
    """`show` has a Refund field: what the customer would get back by cancelling now."""
    w, b = family()
    assert w.shown(b, "Refund").split()[0] == "54.25"
    w.ok("cancel", b)
    assert w.cents(b)[-1] == -5425


def test_b_no_fee_when_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w, b = family()
    w.ok("sailing", "cancel", "S001")
    assert w.paid(b) == 0


def test_b_no_fee_for_moving():
    """The README: a customer who moves gets back the difference between the two fares."""
    w = world()
    b = w.book("S004")
    w.ok("change", b, "S001")
    assert w.cents(b) == [2000, -750]
