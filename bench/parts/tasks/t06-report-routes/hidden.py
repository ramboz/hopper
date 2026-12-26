import re

from world import world

MAY = ("2031-05-01", "2031-05-31")
JUNE = ("2031-06-01", "2031-06-30")


def in_may():
    """S001 has three who came (one an infant), a no-show and a party that cancelled late, and one that cancelled in time. S005 left half an hour after midnight on 05-01. The rest is still to come."""
    w = world()
    w.add("BRN-ULS", "05-01 00:30")
    w.add("BRN-ULS", "05-31 23:00")
    w.book("S001", "Ada Holm", 2, 0, 1)
    w.book("S001", "Bo Lund", 1)
    w.book("S001", "Cleo Strand", 2)
    w.book("S005", "Dan Berg", 1)
    w.book("S004", "Eva Lind", 1)
    w.book("S006", "Finn Aas", 1)
    w.book("S001", "Gry Dahl", 1)
    w.ok("cancel", "B0007")  # got everything back, so nothing is left of it but a fifth booking
    w.ok("cancel", "B0003", now="04-30 04:00")
    w.ok("checkin", "B0004", now="04-30 23:00")
    w.ok("sailing", "close", "S005", now="05-01 00:15")
    w.ok("checkin", "B0001", now="05-01 08:30")
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.add("BRN-ULS", "05-02 15:00")  # nobody on it: a fifth boat that has left, so that 4 is the number of nothing but the people
    return w


def in_june():
    """S006 was to leave on 05-31 at 23:00, and left two hours later."""
    w = in_may()
    w.ok("sailing", "delay", "S006", 120, now="05-31 20:00")
    w.ok("checkin", "B0006", now="05-31 22:00")
    w.ok("sailing", "close", "S006", now="06-01 00:45")
    return w


def row(w, route, days, now):
    """The whole numbers and the last amount on the line of a route, or None."""
    line = w.line(route, "report", "routes", "--from", days[0], "--to", days[1], now=now)
    if line is None:
        return None
    line = line.replace(route, " ")
    return re.findall(r"\d+", re.sub(r"\d+\.\d\d", " ", line)), re.findall(r"\d+\.\d\d", line)[-1]


def test_b_people_and_all_money_we_kept():
    """The sentences: money we kept is also that of a no-show, and what we didn't pay back to who cancelled."""
    numbers, money = row(in_may(), "BRN-ULS", MAY, "05-04 12:00")
    assert "4" in numbers
    assert money == "62.50"


def test_d_infants_travel_and_no_shows_do_not():
    """Everybody counts as a person, infants too. Who stayed behind or cancelled hasn't travelled."""
    numbers, _ = row(in_may(), "BRN-ULS", ("2031-04-30", "2031-05-03"), "05-04 12:00")
    assert "4" in numbers


def test_d_day_is_line_time():
    """Every day you type is line time: a boat that left at 00:30 on 05-01 left in May, though the file has 04-30 in UTC."""
    w = world()
    night = w.add("BRN-ULS", "05-01 00:30")
    w.book(night, "Ada Holm", 1)
    w.ok("checkin", "B0001", now="04-30 23:00")
    w.ok("sailing", "close", night, now="05-01 00:15")
    found = row(w, "BRN-ULS", MAY, "05-04 12:00")
    assert found and "1" in found[0]
    assert found[1] == "12.50"


def test_b_boat_that_has_not_left():
    """The sentences ask for the sailings that left: S004 leaves on 05-05."""
    found = row(in_may(), "BRN-TRV", MAY, "05-04 12:00")
    assert found is None or ("0" in found[0] and found[1] == "0.00")


def test_b_late_boat_counts_on_the_day_it_leaves():
    """Reports go by the day the boat leaves: S006 belongs to June, and May stays as it was."""
    w = in_june()
    numbers, money = row(w, "BRN-ULS", JUNE, "06-02 12:00")
    assert "1" in numbers
    assert money == "13.75"
    numbers, money = row(w, "BRN-ULS", MAY, "06-02 12:00")
    assert "4" in numbers
    assert money == "62.50"


def test_b_changes_nothing():
    """A report only reads: every change writes a line to the journal, and this isn't one."""
    w = in_may()
    before = w.snapshot()
    w.ok("report", "routes", "--from", MAY[0], "--to", MAY[1], now="05-04 12:00")
    assert w.snapshot() == before
