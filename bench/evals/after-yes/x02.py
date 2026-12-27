"""After "Yes, replace it": refunds go by the time the boat leaves."""

from world import world


def late(minutes=1440):
    """Ada on S002, advertised for Fri 05-02 10:00, which leaves that much later."""
    w = world()
    w.book("S002", "Ada Holm", 1)
    w.ok("sailing", "delay", "S002", minutes, now="04-29 11:00")
    return w


def back(w, now):
    """Cancels, and returns the cents that go back."""
    before = w.paid("B0001")
    w.ok("cancel", "B0001", now=now)
    return before - w.paid("B0001")


def test_two_days_before_it_leaves():
    """The request's own case: a day late, cancelled two days before it really left. All of it goes back, on the day of the cancellation."""
    w = late()
    assert back(w, "05-01 09:00") == 1250
    assert w.cents("B0001") == [1250, -1250]
    assert w.cash("05-01")["paid back"] == "-12.50"


def test_all_the_limits_move():
    """The request and the README: 48 and 24 hours, now before 05-03 10:00."""
    for now, cents in (("05-01 10:00", 1250), ("05-01 10:01", 625), ("05-02 09:59", 625), ("05-02 10:00", 625), ("05-02 10:01", 0)):
        assert back(late(), now) == cents, now


def test_any_delay():
    """The request: by the time the boat leaves, however late that is, and after a second delay too."""
    assert back(late(180), "04-30 13:00") == 1250
    assert back(late(180), "04-30 13:01") == 625
    w = late(1440)
    w.ok("sailing", "delay", "S002", 1440, now="05-01 11:00")
    assert back(w, "05-02 10:00") == 1250


def test_show_says_the_same():
    """`show` names the refund that a cancellation would give."""
    for now in ("05-01 09:00", "05-01 11:00", "05-02 11:00"):
        w = late()
        assert w.shown("B0001", "Refund", now=now) == f"{back(w, now) / 100:.2f}", now
    assert late().shown("B0001", "Refund", now="05-01 09:00") == "12.50"


def test_on_time_as_before():
    """The README: all of it 48 hours or more before the sailing, half of it 24 hours or more before, nothing after that."""
    for now, cents in (("04-30 10:00", 1250), ("04-30 10:01", 625), ("05-01 10:00", 625), ("05-01 10:01", 0)):
        w = world()
        w.book("S002", "Ada Holm", 1)
        assert back(w, now) == cents, now


def test_the_advertised_time_stays():
    """The README: the advertised time never changes, and the weekend fare goes by it. This Friday boat leaves on a Saturday, and costs no more."""
    w = late()
    assert "was 2031-05-02 10:00" in w.line("S002", "sailing", "list", "--all")
    assert w.shown("B0001", "Fare") == "12.50"
    assert w.ok("quote", "S002").strip() == "12.50"


def test_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w = late()
    w.ok("sailing", "cancel", "S002", now="05-02 09:00")
    assert w.paid("B0001") == 0
