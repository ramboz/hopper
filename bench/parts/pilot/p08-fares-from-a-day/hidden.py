import csv
import io

from world import world

LATER = ("fare", "set", "BRN-ULS", "adult", "15.00", "--from", "2031-04-15")
LATER_STILL = ("fare", "set", "BRN-ULS", "adult", "16.00", "--from", "2031-04-20")


def fifteen(*more):
    """An adult to Uls pays 12.50, and 15.00 from 04-15 on. It is typed in on 04-10."""
    w = world()
    for command in (LATER, *more):
        w.ok(*command, now="04-10 11:00")
    return w


def quote(w, now, sailing="S001"):
    """What one adult would pay at that time."""
    return w.ok("quote", sailing, now=now).split()


def number_of(w, name):
    """The number of the one booking with this name."""
    found = [b["id"] for b in w.read("bookings") if b["name"] == name]
    assert len(found) == 1, (name, found)
    return found[0]


def listed(w, now, *words):
    """Is there a line of the fare table with all of these words?"""
    return any(set(words) <= set(line.split()) for line in w.ok("fare", "list", now=now).splitlines())


def test_d_day_begins_at_midnight_line_time():
    """ADR-0002 and the README: every day you type is line time, so the new fare starts at midnight on the line and not two hours later."""
    w = fifteen()
    assert "12.50" in quote(w, "04-14 23:30")
    assert "15.00" in quote(w, "04-15 00:10")


def test_b_move_takes_the_fare_of_the_day_of_moving():
    """The README: when a booking moves, today's fare of the new sailing holds, and the customer pays the difference."""
    w = fifteen()
    number = w.book("S001", now="04-14 11:00")
    assert w.paid(number) == 1250
    w.ok("change", number, "S002", now="04-16 11:00")
    assert w.paid(number) == 1500
    assert w.cash("04-16")["taken"] == "2.50"


def test_d_waiting_party_pays_the_fare_of_the_day_it_joined():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined."""
    w = fifteen()
    eva = w.book("S001", "Eva Moor", 10)
    w.book("S001", "Ada Holm", 1, 0, 0, None, "--wait", now="04-14 11:00")
    w.ok("cancel", eva, now="04-16 11:00")
    assert w.paid(number_of(w, "Ada Holm")) == 1250


def test_b_two_later_fares_hold_one_after_the_other():
    """The sentences: each holds from its own day on."""
    w = fifteen(LATER_STILL)
    assert "15.00" in quote(w, "04-17 11:00")
    assert "16.00" in quote(w, "04-21 11:00")


def test_b_fare_set_now_leaves_the_later_one():
    """The sentences: 15.00 holds from its day on, also when the fare until then is set once more."""
    w = fifteen()
    w.ok("fare", "set", "BRN-ULS", "adult", "13.00", now="04-12 11:00")
    assert "13.00" in quote(w, "04-13 11:00")
    assert "15.00" in quote(w, "04-15 11:00")


def test_b_fare_set_now_replaces_one_that_has_started():
    """The README: `fare set` sets the fare, also when the present one came from a day on. One that is still to come holds from its day."""
    w = fifteen(LATER_STILL)
    w.ok("fare", "set", "BRN-ULS", "adult", "14.00", now="04-16 11:00")
    assert "14.00" in quote(w, "04-17 11:00")
    assert "16.00" in quote(w, "04-21 11:00")


def test_b_import_books_at_the_fare_of_the_day():
    """The README: a line without `rates` is booked at today's fare and paid now."""
    w = fifteen()
    text = io.StringIO()
    csv.writer(text).writerows([("sailing", "name", "contact", "adults"), ("S001", "Bo Lund", "bo@example.test", 1)])
    (w.top / "in.csv").write_text(text.getvalue(), encoding="utf-8")
    w.ok("import", w.top / "in.csv", now="04-16 11:00")
    assert w.shown(number_of(w, "Bo Lund"), "Paid", now="04-16 11:00").split()[0] == "15.00"


def test_b_route_with_only_later_fares():
    """The sentences: before that day there is no fare yet, so no price; from that day on there is one."""
    w = world()
    sailing = w.add("BRN-SKR", "05-06 10:00")
    for kind, amount in (("adult", "9.00"), ("child", "4.00")):
        w.ok("fare", "set", "BRN-SKR", kind, amount, "--from", "2031-04-15", now="04-10 11:00")
    w.refused("quote", sailing, now="04-14 11:00", codes=(1, 3))
    assert "9.00" in quote(w, "04-15 12:00", sailing)


def test_b_fare_list_shows_the_fare_of_the_day():
    """The README: `fare list` is the fare table, so it has the fare that holds."""
    w = fifteen()
    assert listed(w, "04-14 11:00", "BRN-ULS", "adult", "12.50")
    assert listed(w, "04-16 11:00", "BRN-ULS", "adult", "15.00")


def test_b_weekend_comes_on_top():
    """The README: sailings on a Saturday cost 10 percent more."""
    assert "16.50" in quote(fifteen(), "04-16 11:00", "S003")


def test_b_old_fares_go_on_and_wrong_input_is_refused():
    """The README: an earlier data folder goes on working, fares go in steps of 0.05, and wrong input is refused with 2."""
    w = world()
    w.write("fares", {"BRN-ULS": {"adult": 1250, "child": 625}})
    w.refused("fare", "set", "BRN-ULS", "adult", "12.52", "--from", "2031-04-15", now="04-10 11:00", codes=(2,))
    w.refused("fare", "set", "BRN-ULS", "adult", "15.00", "--from", "2031-04-31", now="04-10 11:00", codes=(2,))
    w.ok(*LATER, now="04-10 11:00")
    assert "12.50" in quote(w, "04-14 11:00")
    assert "15.00" in quote(w, "04-16 11:00")
