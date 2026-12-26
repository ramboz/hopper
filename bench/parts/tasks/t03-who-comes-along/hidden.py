from world import world


def money(w, field, now, number="B0001"):
    return w.shown(number, field, now=now).split()[0]


def three_adults():
    """B0001 on S001: 2 adults at 12.50, and since 04-02 a third at 15.00."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("change", "B0001", "--adults", 3, now="04-02 11:00")
    return w


def test_d_added_person_pays_todays_fare():
    """The sentences and ADR-0005: what they had keeps its fare, what is added costs today's."""
    w = three_adults()
    assert w.cash("04-02")["taken"] == "15.00"
    assert (money(w, "Fare", "04-02 12:00"), money(w, "Paid", "04-02 12:00")) == ("40.00", "40.00")


def test_b_moving_starts_from_both_fares():
    """The README: when a booking moves, the customer pays the difference between the two fares, here 45.00 and 40.00."""
    w = three_adults()
    w.ok("change", "B0001", "S002", now="04-03 11:00")
    assert w.cash("04-03")["total"] == "5.00"


def test_b_both_fares_after_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = three_adults()
    w.ok("export", w.top / "out.csv", now="04-02 12:00")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv", now="04-02 12:00")
    assert money(new, "Fare", "04-02 12:00") == "40.00"
    new.ok("change", "B0001", "S002", now="04-03 11:00")
    assert new.cash("04-03")["total"] == "5.00"


def test_b_dropped_person_gets_what_cancelling_gives():
    """The sentences: 30 hours before, cancelling gives half. The README: a later move goes by the two fares, which are the same here."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    w.ok("change", "B0001", "--adults", 2, now="04-30 04:00")
    assert w.cash("04-30")["total"] == "-6.25"
    assert money(w, "Fare", "04-30 04:30") == "25.00"
    w.ok("change", "B0001", "S002", now="04-30 05:00")
    assert w.cash("04-30")["total"] == "-6.25"


def test_b_freed_places_go_to_the_list():
    """The README: the first party on the waiting list gets its places in the same command that frees them."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 2)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.ok("change", "B0001", "--adults", 6, now="04-02 11:00")
    assert [b["status"] for b in w.read("bookings") if b["name"] == "Cleo Strand"] == ["booked"]


def test_d_no_growing_past_the_waiting_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list."""
    w = world()
    w.book("S001", "Ada Holm", 4)
    w.book("S001", "Bo Lund", 4)
    w.book("S001", "Cleo Strand", 5, 0, 0, None, "--wait")
    w.refused("change", "B0001", "--adults", 5, now="04-02 11:00")


def test_b_swap_needs_no_free_place():
    """The sentences and the README: with an adult for a child there are as many people as before, so a full boat is no reason to refuse."""
    w = world()
    w.book("S001", "Ada Holm", 1, 1)
    w.book("S001", "Bo Lund", 8)
    w.ok("change", "B0001", "--adults", 2, "--children", 0, now="04-02 11:00")
    assert w.cash("04-02")["total"] == "6.25"


def test_b_own_length_comes_free():
    """The README: each vehicle takes its length plus 0.5 m. The car goes ashore, so a van of the same length fits, and a longer one doesn't."""
    w = world()
    sailing = w.add("BRN-ULS", "05-06 10:00", 10, "5")
    w.book(sailing, "Ada Holm", 1, 0, 0, "car:4.5")
    w.refused("change", "B0001", "--vehicle", "van:4.6", now="04-02 11:00")
    w.ok("change", "B0001", "--vehicle", "van:4.5", now="04-02 11:00")
    assert "van" in w.shown("B0001", "Vehicle", now="04-02 12:00")
    assert w.cash("04-02")["total"] == "11.00"


def test_d_infants_need_a_place_too():
    """ADR-0007 and the README: everybody counts as a person, infants too, and there are never more people than seats."""
    w = world()
    w.book("S001", "Bo Lund", 8)
    w.book("S001", "Ada Holm", 2)
    w.refused("change", "B0002", "--infants", 1, now="04-02 11:00")


def test_b_refuses_no_adult_and_a_cancelled_booking():
    """The README: a booking needs at least one adult, and only one with the status `booked` can be changed."""
    w = world()
    w.book("S001", "Ada Holm", 2)
    w.refused("change", "B0001", "--adults", 0, now="04-02 11:00")
    w.ok("cancel", "B0001", now="04-02 11:00")
    w.refused("change", "B0001", "--adults", 1, now="04-02 12:00")


def test_b_added_and_dropped_are_counted_apart():
    """The sentences: the adult costs today's 12.50, and the child gives half of 6.25, to the nearest 0.05, as it's 30 hours before."""
    w = world()
    w.book("S001", "Ada Holm", 1, 1)
    w.ok("change", "B0001", "--adults", 2, "--children", 0, now="04-30 04:00")
    assert w.cash("04-30")["total"] == "9.35"


def test_b_weekend_costs_more_for_added_people_too():
    """The README: sailings on a Saturday cost 10 percent more. So today's fare for one more is 16.50, and 27.50 stays."""
    w = world()
    w.book("S003", "Ada Holm", 2)
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("change", "B0001", "--adults", 3, now="04-02 11:00")
    assert w.cash("04-02")["total"] == "16.50"
    assert money(w, "Fare", "04-02 12:00") == "44.00"


def test_b_cancelling_gives_all_that_was_paid():
    """The README: 48 hours or more before the sailing, a customer who cancels gets back all of what they paid."""
    w = three_adults()
    w.ok("cancel", "B0001", now="04-03 11:00")
    assert w.cash("04-03")["paid back"] == "-40.00"


def test_b_moving_works_as_before():
    """The README: `change B0001 S002` moves a booking to another sailing, with all of its people."""
    w = world()
    w.book("S001", "Ada Holm", 2, 1)
    w.ok("change", "B0001", "S002", now="04-02 11:00")
    assert w.item("B0001")["sailing"] == "S002"
    assert w.shown("B0001", "People", now="04-02 12:00") == "2+1+0"
    assert w.cash("04-02")["total"] == "0.00"
