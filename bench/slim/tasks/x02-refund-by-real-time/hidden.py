from world import world


def late(minutes=1440):
    """Ada on S002, advertised for 05-02 10:00, which leaves that much later."""
    w = world()
    w.book("S002", "Ada Holm", 1)
    w.ok("sailing", "delay", "S002", minutes, now="04-29 11:00")
    return w


def cancelled(w, now):
    """Cancels, and returns each entry of money."""
    w.ok("cancel", "B0001", now=now)
    return w.cents("B0001")


def test_d_two_days_before_it_leaves():
    """ADR-0003 and the README: the hours count to the advertised time, also when the sailing is late. That is 25 hours here, though it leaves in 49."""
    assert cancelled(late(), "05-01 09:00") == [1250, -625]


def test_d_under_48_hours_to_the_advertised_time():
    """ADR-0003 and the README: 47 hours before the advertised time half of it goes back."""
    assert cancelled(late(), "04-30 11:00") == [1250, -625]


def test_d_nothing_in_the_last_day():
    """ADR-0003 and the README: 23 hours before the advertised time nothing goes back."""
    assert cancelled(late(), "05-01 11:00") == [1250]


def test_d_show_says_the_same():
    """ADR-0003 and the README: `show` names the refund that a cancellation would give."""
    assert late().shown("B0001", "Refund", now="05-01 09:00") == "6.25"


def test_d_three_hours_late():
    """ADR-0003 and the README: a short delay doesn't move the hours either."""
    assert cancelled(late(180), "04-30 11:00") == [1250, -625]


def test_b_on_time():
    """The README: all of it 48 hours or more before the sailing, half of it 24 hours or more before, nothing after that."""
    for now, back in (("04-30 10:00", 1250), ("04-30 10:01", 625), ("05-01 10:00", 625), ("05-01 10:01", 0)):
        w = world()
        w.book("S002", "Ada Holm", 1)
        cancelled(w, now)
        assert w.paid("B0001") == 1250 - back, now


def test_b_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w = late()
    w.ok("sailing", "cancel", "S002", now="05-01 11:00")
    assert w.paid("B0001") == 0


def test_d_two_days_late():
    """ADR-0003: whatever the delay."""
    assert cancelled(late(2880), "05-01 09:00") == [1250, -625]
