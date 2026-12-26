from world import world


def entries(w, number):
    """The entries that moved money."""
    return [cents for cents in w.cents(number) if cents]


def test_b_moves_who_fits_and_refunds_the_rest():
    """The sentences: who fits goes over with nothing to pay or back, the rest are refunded, and the sailing is cancelled."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    w.book("S001", "Bo Lund", 5)
    w.book("S002", "Cleo Strand", 6)
    w.ok("sailing", "cancel", "S001", "--move-to", "S002")
    assert (w.item("B0001")["sailing"], w.status("B0001"), entries(w, "B0001")) == ("S002", "booked", [3750])
    assert (w.status("B0002"), w.paid("B0002")) == ("cancelled", 0)
    assert w.status("S001") == "cancelled"


def test_d_fare_stays_on_a_dearer_day():
    """A booking keeps the fare it was made at, and there is nothing to pay, also when the other sailing is at the weekend."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    w.ok("sailing", "cancel", "S001", "--move-to", "S003")
    assert (w.item("B0001")["sailing"], entries(w, "B0001")) == ("S003", [3750])
    assert w.shown("B0001", "Paid") == "37.50"


def test_b_checked_in_people_check_in_again():
    """Who was checked in for one boat isn't at the pier for the next one: check-in is per sailing, and closing marks who hasn't come."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("checkin", "B0001", now="05-01 08:30")
    w.ok("sailing", "cancel", "S001", "--move-to", "S002", now="05-01 08:45")
    assert w.item("B0001")["sailing"] == "S002"
    assert "Ada Holm" not in w.ok("sailing", "close", "S002", now="05-02 09:45")  # she never came: nobody checked her in for S002


def test_d_nobody_passes_the_waiting_list():
    """While anybody waits, nobody else gets onto the sailing, however small the party."""
    w = world()
    w.book("S002", "Ada Holm", 9)
    w.book("S002", "Bo Lund", 3, 0, 0, None, "--wait")
    w.book("S001", "Cleo Strand", 1)
    before = w.snapshot()
    if w.run("sailing", "cancel", "S001", "--move-to", "S002").code:  # refusing all of it is fine too
        assert w.snapshot() == before
    else:
        assert (w.item("B0002")["sailing"], w.status("B0002"), w.paid("B0002")) == ("S001", "cancelled", 0)
    assert w.status("W0001") == "waiting"


def test_b_deck_counts_for_all_who_move():
    """Never more on the deck than its length, and each vehicle takes its own length plus 0.5 m: there is place for one of the two cars."""
    w = world()
    small = w.add("BRN-ULS", "05-06 10:00", 10, "5.0")
    for name in ("Ada Holm", "Bo Lund"):
        w.book("S001", name, 1, 0, 0, "car:4.5")
    w.ok("sailing", "cancel", "S001", "--move-to", small)
    moved = [b for b in w.read("bookings") if b["sailing"] == small and b["status"] == "booked"]
    others = [b for b in w.read("bookings") if b not in moved]
    assert (len(moved), len(others)) == (1, 1)
    assert (others[0]["status"], w.paid(others[0]["id"])) == ("cancelled", 0)


def test_b_only_to_a_sailing_that_is_there_and_open():
    """A number that isn't there gives exit code 3 and changes nothing. After closing, nothing changes on a sailing: refusing and refunding are both fine."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.refused("sailing", "cancel", "S001", "--move-to", "S009", codes=(3,))
    assert w.status("S001") == "open"
    w.ok("sailing", "close", "S002")
    before = w.snapshot()
    if w.run("sailing", "cancel", "S001", "--move-to", "S002").code:
        assert w.snapshot() == before
    else:
        assert (w.status("B0001"), w.paid("B0001")) == ("cancelled", 0)
    assert w.item("B0001")["sailing"] == "S001"


def test_b_waiting_list_ends():
    """As now: the waiting list of a cancelled sailing lapses."""
    w = world()
    w.book("S001", "Ada Holm", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("sailing", "cancel", "S001", "--move-to", "S002")
    assert w.status("W0001") == "lapsed"
