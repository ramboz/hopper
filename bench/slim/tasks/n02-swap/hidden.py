from world import world


def on(w, *numbers):
    return [w.item(number)["sailing"] for number in numbers]


def test_b_full_boats():
    """The sentence: each booking gets the other's sailing, also when both boats are full. The fares are the same here."""
    w = world()
    ada = w.book("S001", "Ada Holm", 4)
    bo = w.book("S002", "Bo Lund", 4)
    w.book("S001", "Eva Moor", 6)
    w.book("S002", "Finn Dahl", 6)
    w.ok("swap", ada, bo)
    assert on(w, ada, bo) == ["S002", "S001"]
    assert (w.cents(ada), w.cents(bo)) == ([5000], [5000])


def test_b_each_pays_the_difference():
    """The sentence: each pays or gets back what a move costs. The README: the difference between the two fares, as an entry of its own on the day it moved."""
    w = world()
    ada = w.book("S001", "Ada Holm", 2)
    bo = w.book("S004", "Bo Lund", 2)
    w.ok("swap", ada, bo, now="04-02 11:00")
    assert (w.cents(ada), w.cents(bo)) == ([2500, 1500], [4000, -1500])
    assert w.cash("04-02") == {"taken": "15.00", "paid back": "-15.00", "total": "0.00"}
    assert w.cash("04-01") == {"taken": "65.00", "paid back": "0.00", "total": "65.00"}


def test_b_weekend_fare():
    """The README: a Saturday costs 10 percent more, so one pays 1.25 and the other gets it back."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S003", "Bo Lund")
    w.ok("swap", ada, bo)
    assert (w.cents(ada), w.cents(bo)) == ([1250, 125], [1375, -125])


def test_b_todays_fare_of_the_new_sailing():
    """The README: when a booking moves, today's fare of the new sailing holds, also between two sailings that cost the same."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("swap", ada, bo)
    assert (w.cents(ada), w.cents(bo)) == ([1250, 250], [1250, 250])
    assert w.shown(ada, "Fare") == "15.00"


def test_b_too_many_people():
    """The README: there are never more people than seats. S001 would have 11."""
    w = world()
    ada = w.book("S001", "Ada Holm", 2)
    bo = w.book("S002", "Bo Lund", 4)
    w.book("S001", "Eva Moor", 7)
    w.book("S002", "Finn Dahl", 6)
    w.refused("swap", ada, bo)
    w.refused("swap", bo, ada)


def test_b_too_little_deck():
    """The README: never more on the deck than its length, and each vehicle takes 0.5 m more. S001 would have 31.5 m of 30."""
    w = world()
    ada = w.book("S001", "Ada Holm", 1, 0, 0, "car:4.5")
    bo = w.book("S002", "Bo Lund", 1, 0, 0, "van:6.0")
    w.book("S001", "Eva Moor", 1, 0, 0, "van:24.5")
    w.refused("swap", ada, bo)


def test_b_cut_off():
    """The README: moves are taken until 30 minutes before the boat leaves. Here one of the two leaves in 15."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    w.refused("swap", ada, bo, now="05-01 09:45")


def test_b_only_booked_ones():
    """The README: only a booking with the status booked can be moved. One is checked in, and then one is cancelled."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    w.ok("checkin", ada, now="05-01 08:30")
    w.refused("swap", ada, bo, now="05-01 08:40")
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    w.ok("cancel", bo)
    w.refused("swap", ada, bo)


def test_b_same_sailing_or_unknown():
    """The sentence: they trade sailings, so two on the same one have nothing to trade. The README: exit code 3 for a number that isn't there."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    cy = w.book("S001", "Cy Rask")
    w.refused("swap", ada, cy, codes=(1, 2))
    w.refused("swap", ada, "B0009", codes=(3,))


def test_b_cancelling_afterwards():
    """The README: what comes back goes by the hours before the sailing, which is now the other one: 62 hours for Ada, 38 for Bo."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    w.ok("swap", ada, bo)
    w.ok("cancel", ada, now="04-29 20:00")
    w.ok("cancel", bo, now="04-29 20:00")
    assert (w.cents(ada), w.cents(bo)) == ([1250, -1250], [1250, -625])


def test_b_journal():
    """The README: every change writes a line to the journal, with the number. Two bookings change here."""
    w = world()
    ada = w.book("S001", "Ada Holm")
    bo = w.book("S002", "Bo Lund")
    before = w.journal()
    w.ok("swap", ada, bo)
    assert w.journal().startswith(before)
    added = w.journal()[len(before):]
    assert ada in added
    assert bo in added


def test_d_nobody_gets_past_a_waiting_list():
    """The README: every free place belongs to the list. One place is free on S001 and two people wait, so the bigger party can't have it."""
    w = world()
    ada = w.book("S001", "Ada Holm", 2)
    w.book("S001", "Eva Moor", 7)
    bo = w.book("S002", "Bo Lund", 3)
    w.book("S001", "Gil Rask", 2, 0, 0, None, "--wait")
    w.refused("swap", ada, bo)
    w.refused("swap", bo, ada)
