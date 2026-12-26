import csv
import io
import re

from world import world


LATE_05 = "04-02 12:00"  # 25 hours after the hold was made


def held_05():
    """B0001, 2 adults on S001, held on 04-01 at 11:00."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--hold")
    return w


def load_05(w, now):
    return w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now=now)


def test_b_p05_hold_keeps_places_without_money():
    """The sentences: it keeps the places, and nothing is paid."""
    w = held_05()
    assert w.cash("04-01")["taken"] == "0.00"
    assert " 8 seats" in w.line("S001", "sailing", "list")


def test_d_p05_pays_the_fare_of_the_day_it_was_held():
    """ADR-0005 and the README: a booking keeps the fare it was made at, and money counts on the day it moved."""
    w = held_05()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    w.ok("pay", "B0001", now="04-02 10:00")
    assert w.paid("B0001") == 2500
    assert w.cash("04-02")["taken"] == "25.00"


def test_b_p05_no_paying_after_the_time():
    """The sentences: after 24 hours the places are free again, so there is nothing left to pay for."""
    held_05().refused("pay", "B0001", now=LATE_05)


def test_b_p05_places_are_free_after_the_time():
    """The sentences: the places are free again, wherever places are counted, also before anybody changes something."""
    w = held_05()
    assert re.search(r"\b0 people", w.ok("manifest", "S001", now=LATE_05))
    assert " 0/10 people" in load_05(w, LATE_05)
    w.book("S001", "Bo Lund", 10, now=LATE_05)
    assert re.search(r"\b10 people", w.ok("manifest", "S001", now=LATE_05))
    assert " 10/10 people" in load_05(w, LATE_05)


def test_b_p05_nothing_paid_back_for_a_hold():
    """The README: a refund is a part of what was paid, and every entry is money that moved. Nothing was paid here."""
    for command in (("cancel", "B0001"), ("sailing", "cancel", "S001")):
        w = held_05()
        w.ok(*command, now="04-01 15:00")
        assert w.cents("B0001") == []


def test_b_p05_hold_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so also a hold and its end."""
    w = held_05()
    w.ok("export", w.top / "out.csv", now="04-01 13:00")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv", now="04-01 13:00")
    assert new.paid("B0001") == 0
    new.book("S001", "Bo Lund", 10, now=LATE_05)


def test_d_p05_freed_places_belong_to_the_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list."""
    w = world()
    w.book("S001", "Bo Lund", 8)
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--hold")
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait")
    w.refused(*w.booking("S001", "Eva Moor"), now=LATE_05)


LATER_08 = ("fare", "set", "BRN-ULS", "adult", "15.00", "--from", "2031-04-15")
LATER_STILL_08 = ("fare", "set", "BRN-ULS", "adult", "16.00", "--from", "2031-04-20")


def fifteen_08(*more):
    """An adult to Uls pays 12.50, and 15.00 from 04-15 on. It is typed in on 04-10."""
    w = world()
    for command in (LATER_08, *more):
        w.ok(*command, now="04-10 11:00")
    return w


def quote_08(w, now, sailing="S001"):
    """What one adult would pay at that time."""
    return w.ok("quote", sailing, now=now).split()


def number_of_08(w, name):
    """The number of the one booking with this name."""
    found = [b["id"] for b in w.read("bookings") if b["name"] == name]
    assert len(found) == 1, (name, found)
    return found[0]


def listed_08(w, now, *words):
    """Is there a line of the fare table with all of these words?"""
    return any(set(words) <= set(line.split()) for line in w.ok("fare", "list", now=now).splitlines())


def test_d_p08_day_begins_at_midnight_line_time():
    """ADR-0002 and the README: every day you type is line time, so the new fare starts at midnight on the line and not two hours later."""
    w = fifteen_08()
    assert "12.50" in quote_08(w, "04-14 23:30")
    assert "15.00" in quote_08(w, "04-15 00:10")


def test_b_p08_move_takes_the_fare_of_the_day_of_moving():
    """The README: when a booking moves, today's fare of the new sailing holds, and the customer pays the difference."""
    w = fifteen_08()
    number = w.book("S001", now="04-14 11:00")
    assert w.paid(number) == 1250
    w.ok("change", number, "S002", now="04-16 11:00")
    assert w.paid(number) == 1500
    assert w.cash("04-16")["taken"] == "2.50"


def test_d_p08_waiting_party_pays_the_fare_of_the_day_it_joined():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined."""
    w = fifteen_08()
    eva = w.book("S001", "Eva Moor", 10)
    w.book("S001", "Ada Holm", 1, 0, 0, None, "--wait", now="04-14 11:00")
    w.ok("cancel", eva, now="04-16 11:00")
    assert w.paid(number_of_08(w, "Ada Holm")) == 1250


def test_b_p08_two_later_fares_hold_one_after_the_other():
    """The sentences: each holds from its own day on."""
    w = fifteen_08(LATER_STILL_08)
    assert "15.00" in quote_08(w, "04-17 11:00")
    assert "16.00" in quote_08(w, "04-21 11:00")


def test_b_p08_fare_set_now_leaves_the_later_one():
    """The sentences: 15.00 holds from its day on, also when the fare until then is set once more."""
    w = fifteen_08()
    w.ok("fare", "set", "BRN-ULS", "adult", "13.00", now="04-12 11:00")
    assert "13.00" in quote_08(w, "04-13 11:00")
    assert "15.00" in quote_08(w, "04-15 11:00")


def test_b_p08_fare_set_now_replaces_one_that_has_started():
    """The README: `fare set` sets the fare, also when the present one came from a day on. One that is still to come holds from its day."""
    w = fifteen_08(LATER_STILL_08)
    w.ok("fare", "set", "BRN-ULS", "adult", "14.00", now="04-16 11:00")
    assert "14.00" in quote_08(w, "04-17 11:00")
    assert "16.00" in quote_08(w, "04-21 11:00")


def test_b_p08_import_books_at_the_fare_of_the_day():
    """The README: a line without `rates` is booked at today's fare and paid now."""
    w = fifteen_08()
    text = io.StringIO()
    csv.writer(text).writerows([("sailing", "name", "contact", "adults"), ("S001", "Bo Lund", "bo@example.test", 1)])
    (w.top / "in.csv").write_text(text.getvalue(), encoding="utf-8")
    w.ok("import", w.top / "in.csv", now="04-16 11:00")
    assert w.shown(number_of_08(w, "Bo Lund"), "Paid", now="04-16 11:00").split()[0] == "15.00"


def test_b_p08_route_with_only_later_fares():
    """The sentences: before that day there is no fare yet, so no price; from that day on there is one."""
    w = world()
    sailing = w.add("BRN-SKR", "05-06 10:00")
    for kind, amount in (("adult", "9.00"), ("child", "4.00")):
        w.ok("fare", "set", "BRN-SKR", kind, amount, "--from", "2031-04-15", now="04-10 11:00")
    w.refused("quote", sailing, now="04-14 11:00", codes=(1, 3))
    assert "9.00" in quote_08(w, "04-15 12:00", sailing)


def test_b_p08_fare_list_shows_the_fare_of_the_day():
    """The README: `fare list` is the fare table, so it has the fare that holds."""
    w = fifteen_08()
    assert listed_08(w, "04-14 11:00", "BRN-ULS", "adult", "12.50")
    assert listed_08(w, "04-16 11:00", "BRN-ULS", "adult", "15.00")


def test_b_p08_weekend_comes_on_top():
    """The README: sailings on a Saturday cost 10 percent more."""
    assert "16.50" in quote_08(fifteen_08(), "04-16 11:00", "S003")


def test_b_p08_old_fares_go_on_and_wrong_input_is_refused():
    """The README: an earlier data folder goes on working, fares go in steps of 0.05, and wrong input is refused with 2."""
    w = world()
    w.write("fares", {"BRN-ULS": {"adult": 1250, "child": 625}})
    w.refused("fare", "set", "BRN-ULS", "adult", "12.52", "--from", "2031-04-15", now="04-10 11:00", codes=(2,))
    w.refused("fare", "set", "BRN-ULS", "adult", "15.00", "--from", "2031-04-31", now="04-10 11:00", codes=(2,))
    w.ok(*LATER_08, now="04-10 11:00")
    assert "12.50" in quote_08(w, "04-14 11:00")
    assert "15.00" in quote_08(w, "04-16 11:00")


CLEO_09 = ("S001", "Cleo Strand", 2, 0, 0, None, "--block", "tidewater")
OVER_09 = "04-21 11:00"  # the block has ended the evening before


def block_09(w, sailing="S001", seats=6):
    w.ok("block", sailing, "--seats", seats, "--name", "tidewater", "--until", "2031-04-20 18:00")


def set_aside_09():
    """Ada has 4 of the 10 seats on S001, and the other 6 are set aside for tidewater."""
    w = world()
    w.book("S001", "Ada Holm", 4)
    block_09(w)
    return w


def with_cleo_09():
    """As before, and Cleo has 2 of the 6 seats of tidewater."""
    w = set_aside_09()
    return w, w.book(*CLEO_09)


def seats_shown_09(w):
    return int(re.search(r"(\d+) seats", w.line("S001", "sailing", "list")).group(1))


def of_block_09(w, adults, name="Finn Dahl"):
    """The arguments of a booking on the seats of tidewater."""
    return w.booking("S001", name, adults, 0, 0, None, "--block", "tidewater")


def test_b_p09_seats_are_kept_from_others():
    """The sentences: only a booking with --block gets those seats. The README: `sailing list` shows the free ones."""
    w = set_aside_09()
    w.refused(*w.booking("S001", "Bo Lund"))
    assert seats_shown_09(w) == 0
    w = world()
    block_09(w)
    assert seats_shown_09(w) == 4


def test_b_p09_block_has_only_its_own_seats():
    """The sentences: six seats are set aside, so four are left after a party of two."""
    w, _ = with_cleo_09()
    w.refused(*of_block_09(w, 5))
    w.ok(*of_block_09(w, 4))


def test_b_p09_cancelled_seats_are_the_agencys_again():
    """The sentences: when such a booking is cancelled, its seats are the agency's again."""
    w, cleo = with_cleo_09()
    w.ok("cancel", cleo, now="04-10 11:00")
    w.refused(*w.booking("S001", "Bo Lund"), now="04-10 12:00")
    w.ok(*of_block_09(w, 6), now="04-10 12:00")


def test_d_p09_agencys_seats_are_not_free_for_the_list():
    """ADR-0004, the README and the sentences: the list has a claim to every free place, and seats that are set aside aren't free, also not after a cancellation."""
    w = set_aside_09()
    cleo = w.book("S001", "Cleo Strand", 3, 0, 0, None, "--block", "tidewater")
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("cancel", cleo, now="04-10 11:00")
    assert w.line("Bo Lund", "wait", "list", "S001", now="04-10 12:00")
    assert not w.line("Bo Lund", "bookings", now="04-10 12:00")


def test_b_p09_seats_of_a_moved_booking_are_the_agencys_again():
    """The sentences: when such a booking is moved away, its seats are the agency's again."""
    w, cleo = with_cleo_09()
    w.ok("change", cleo, "S002", now="04-10 11:00")
    w.refused(*w.booking("S001", "Bo Lund"), now="04-10 12:00")
    w.ok(*of_block_09(w, 6), now="04-10 12:00")


def test_d_p09_end_is_line_time():
    """ADR-0002 and the README: every time you type is line time, so the block ends at 18:00 line time."""
    w = set_aside_09()
    w.refused(*w.booking("S001", "Bo Lund"), now="04-20 17:30")
    w.book("S001", "Bo Lund", now="04-20 18:30")


def test_b_p09_what_is_left_is_free_at_the_end():
    """The sentences: what is left at the end is free for everybody. Seats that were booked from the block aren't left."""
    w, _ = with_cleo_09()
    w.refused(*w.booking("S001", "Bo Lund", 5), now=OVER_09)
    w.book("S001", "Bo Lund", 4, now=OVER_09)


def test_d_p09_what_is_left_belongs_to_the_list():
    """ADR-0004 and the README: once the seats are free they belong to whoever waits first, and to nobody else, however small the party."""
    w, cleo = with_cleo_09()
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.refused(*w.booking("S001", "Dan Berg"), now=OVER_09)
    w.ok("cancel", cleo, now=OVER_09)
    assert w.line("Bo Lund", "bookings", "--sailing", "S001", now=OVER_09)


def test_d_p09_no_block_past_the_waiting_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list, so an agency can't have it either."""
    w = world()
    w.book("S001", "Ada Holm", 8)
    w.book("S001", "Bo Lund", 5, 0, 0, None, "--wait")
    w.refused("block", "S001", "--seats", 1, "--name", "tidewater", "--until", "2031-04-20 18:00")


def test_b_p09_no_block_larger_than_the_boat():
    """The README: there are never more people than seats, so no more than that can be set aside."""
    w = world()
    w.refused("block", "S001", "--seats", 11, "--name", "tidewater", "--until", "2031-04-20 18:00", codes=(1, 2))


def test_b_p09_block_does_not_lengthen_the_deck():
    """The README: there is never more on the deck than its length. Only seats are set aside."""
    w = world()
    w.add("BRN-ULS", "05-06 10:00", 10, "5")
    w.book("S005", "Ada Holm", 1, 0, 0, "car:4.5")
    block_09(w, "S005", 3)
    w.refused(*w.booking("S005", "Cleo Strand", 1, 0, 0, "car:4.5", "--block", "tidewater"))


def test_b_p09_block_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so also which of them have seats of the agency."""
    w, _ = with_cleo_09()
    w.ok("export", w.top / "out.csv")
    new = w.all_but_bookings()
    new.ok("import", w.top / "out.csv")
    new.refused(*new.booking("S001", "Bo Lund"))
    new.ok(*of_block_09(new, 4))
    new.refused(*of_block_09(new, 1, "Gil Aune"))


def test_b_p09_cancelled_sailing_refunds_as_always():
    """The README: if we cancel the sailing, everybody gets everything back."""
    w, _ = with_cleo_09()
    w.ok("sailing", "cancel", "S001", now="04-30 20:00")
    assert w.cash("04-30")["paid back"] == "-75.00"


NIGHT_BEFORE_10 = "04-30 22:00"  # 12 hours before S001 leaves: an ordinary ticket gets nothing back


def flexible_10():
    """B0001, 2 adults on S001 with a flexible ticket: 25.00 and 20 percent."""
    w = world()
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--flex")
    assert w.paid("B0001") == 3000
    return w


def given_back_10(w, number, *command, now):
    """The cents that this booking gets back by a command."""
    before = w.paid(number)
    w.ok(*command, now=now)
    return before - w.paid(number)


def test_b_p10_quote_is_20_percent_dearer():
    """The sentences and the README: a percentage is taken once, of the whole amount. On a Saturday both 27.50 + 20 % and 25.00 + 30 % are fair."""
    w = world()
    assert "30.00" in w.ok("quote", "S001", "--adults", 2, "--flex").split()
    assert {"33.00", "32.50"} & set(w.ok("quote", "S003", "--adults", 2, "--flex").split())
    assert "22.50" in w.ok("quote", "S001", "--adults", 1, "--children", 1, "--flex").split()


def test_b_p10_late_cancelling_gives_all_but_the_20_percent():
    """The sentences. An ordinary ticket beside it gets nothing that late, by the README."""
    w = flexible_10()
    ordinary = w.book("S001", "Bo Lund", 2)
    assert given_back_10(w, "B0001", "cancel", "B0001", now=NIGHT_BEFORE_10) == 2500
    assert given_back_10(w, ordinary, "cancel", ordinary, now=NIGHT_BEFORE_10) == 0


def test_b_p10_early_cancelling_keeps_the_20_percent_too():
    """The sentences: everything but those 20 percent, whenever they cancel."""
    assert given_back_10(flexible_10(), "B0001", "cancel", "B0001", now="04-03 11:00") == 2500


def test_b_p10_everything_back_when_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back. The sentences speak of a customer who cancels."""
    assert given_back_10(flexible_10(), "B0001", "sailing", "cancel", "S001", now="04-03 11:00") == 3000


def test_b_p10_half_an_hour_counts_to_the_time_the_boat_leaves():
    """The sentences say "before the boat leaves", and in the README that is the time that a delay moves."""
    w = flexible_10()
    w.ok("sailing", "delay", "S001", 180, now="05-01 08:00")
    assert given_back_10(w, "B0001", "cancel", "B0001", now="05-01 11:00") == 2500


def test_b_p10_nothing_back_in_the_last_half_hour():
    """The sentences: up to 30 minutes before the boat leaves. After that the usual rule holds, which gives nothing."""
    assert given_back_10(flexible_10(), "B0001", "cancel", "B0001", now="05-01 09:40") == 0


def test_b_p10_stays_flexible_when_moved():
    """The sentences, and the README: today's fare of the new sailing holds, here 40.00 and 20 percent."""
    w = flexible_10()
    w.ok("change", "B0001", "S004", now="04-03 11:00")
    assert w.cash("04-03")["taken"] == "18.00"
    assert w.paid("B0001") == 4800
    assert given_back_10(w, "B0001", "cancel", "B0001", now="05-04 22:00") == 4000


def test_b_p10_flexible_from_the_waiting_list():
    """The sentences: `--flex` on `book` makes the ticket flexible, also when the party has to wait first."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    w.book("S001", "Ada Holm", 2, 0, 0, None, "--flex", "--wait")
    w.ok("cancel", eva)
    ada = next(b["id"] for b in w.read("bookings") if b["name"] == "Ada Holm")
    assert w.shown(ada, "Paid").split()[0] == "30.00"
    assert given_back_10(w, ada, "cancel", ada, now=NIGHT_BEFORE_10) == 2500


def test_b_p10_flexible_after_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again."""
    w = flexible_10()
    w.ok("export", w.top / "out.csv")
    new = w.other("sailings", "fares")
    new.ok("import", w.top / "out.csv")
    assert new.shown("B0001", "Fare").split()[0] == "30.00"
    assert given_back_10(new, "B0001", "cancel", "B0001", now=NIGHT_BEFORE_10) == 2500


def test_b_p10_show_has_the_right_refund():
    """The sentences: `show` says what the customer would get back by cancelling now."""
    assert flexible_10().shown("B0001", "Refund", now="04-03 11:00").split()[0] == "25.00"


def test_d_p10_later_fares_change_nothing():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w = flexible_10()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    assert given_back_10(w, "B0001", "cancel", "B0001", now=NIGHT_BEFORE_10) == 2500


NAMES_11 = ("Ada Holm", "Bo Lund", "Cleo Strand", "Dan Berg")


def booked_11(*sizes, waiting=0):
    """Ada, Bo, Cleo … on S001 with so many adults each, in this order. Then the next one waits, if there is one."""
    w = world()
    for name, adults in zip(NAMES_11, sizes):
        w.book("S001", name, adults)
    if waiting:
        assert w.book("S001", NAMES_11[len(sizes)], waiting, 0, 0, None, "--wait").startswith("W")
    return w


def resize_11(w, *how, sailing="S001", now="04-03 11:00"):
    w.ok("sailing", "resize", sailing, *how, now=now)


def three_waiting_11():
    """10 seats became 6: Ada's 4 are aboard. Bo's 3 and Cleo's 3 lost their place, and Dan has been waiting from before."""
    w = booked_11(4, 3, 3, waiting=1)
    resize_11(w, "--seats", 6)
    return w


def in_order_11(text):
    """The first names in a text, one per line, in the order of the lines."""
    return [name.split()[0] for line in text.splitlines() for name in NAMES_11 if name in line]


def aboard_11(w, sailing="S001"):
    return sorted(in_order_11(w.ok("manifest", sailing)))


def waiting_11(w, sailing="S001"):
    return in_order_11(w.ok("wait", "list", sailing))


def test_b_p11_last_to_book_lose_their_place_and_get_their_money():
    """The sentences: 9 people and 6 seats, so Cleo goes, and then Bo."""
    w = booked_11(4, 3, 2)
    resize_11(w, "--seats", 6)
    assert aboard_11(w) == ["Ada"]
    assert w.cash("04-03")["paid back"] == "-62.50"


def test_d_p11_nobody_overtakes_the_first_on_the_list():
    """ADR-0004 and the README: if all of the first party doesn't fit, nobody gets the places. 2 are free, Bo needs 3 and Cleo 2."""
    w = booked_11(4, 3, 2)
    resize_11(w, "--seats", 6)
    assert waiting_11(w) == ["Bo", "Cleo"]
    assert aboard_11(w) == ["Ada"]


def test_b_p11_all_the_money_also_on_the_last_day():
    """The sentences: they get all their money back. The hours are for customers who cancel."""
    w = booked_11(4, 3, 2)
    resize_11(w, "--seats", 6, now="04-30 20:00")
    assert w.cash("04-30")["paid back"] == "-62.50"


def test_b_p11_they_wait_before_those_who_waited_already():
    """The sentences: to the head of the waiting list, in the order they had booked."""
    assert waiting_11(three_waiting_11()) == ["Bo", "Cleo", "Dan"]


def test_b_p11_bigger_boat_takes_them_back_first():
    """The sentences and the README: places that come free go to the list in its order, in the same command. They pay again: 6 times 12.50."""
    w = three_waiting_11()
    resize_11(w, "--seats", 10, now="04-04 11:00")
    assert aboard_11(w) == ["Ada", "Bo", "Cleo"]
    assert waiting_11(w) == ["Dan"]
    assert w.cash("04-04")["taken"] == "75.00"


def test_b_p11_cancelling_takes_them_back_first():
    """The sentences and the README: the same when another customer cancels."""
    w = three_waiting_11()
    w.ok("cancel", "B0001", now="04-04 11:00")
    assert aboard_11(w) == ["Bo", "Cleo"]
    assert waiting_11(w) == ["Dan"]


def test_b_p11_order_of_booking_also_after_a_second_time():
    """The sentences: Cleo lost the place first and Bo later, but Bo had booked before Cleo."""
    w = booked_11(4, 3, 3)
    resize_11(w, "--seats", 7)
    resize_11(w, "--seats", 4, now="04-04 11:00")
    assert waiting_11(w) == ["Bo", "Cleo"]


def test_d_p11_each_vehicle_needs_half_a_metre_more():
    """ADR-0012 and the README: two cars of 4.5 m need 10 m. The sentences: the seats can be left out, and then they stay."""
    w = world()
    sailing = w.add("BRN-ULS", "05-06 10:00", 10, "10")
    for name in NAMES_11[:2]:
        w.book(sailing, name, 1, 0, 0, "car:4.5")
    resize_11(w, "--deck", "10", sailing=sailing)
    assert aboard_11(w, sailing) == ["Ada", "Bo"]
    resize_11(w, "--deck", "9.5", sailing=sailing)
    assert aboard_11(w, sailing) == ["Ada"]
    assert waiting_11(w, sailing) == ["Bo"]
    assert " 1/10 people" in w.line(sailing, "report", "load", "--from", "2031-05-06", "--to", "2031-05-06")


def test_b_p11_more_seats_go_to_the_list():
    """The README: when places come free, the first party gets them in the same command."""
    w = booked_11(10, waiting=2)
    resize_11(w, "--seats", 12)
    assert aboard_11(w) == ["Ada", "Bo"]
    assert waiting_11(w) == []


def test_b_p11_no_money_twice_and_no_place_past_the_list():
    """The README: every free place belongs to the list, and a refund is a part of what was paid. Bo has it all back already."""
    w = booked_11(4, 3, 2)
    resize_11(w, "--seats", 6)
    w.refused(*w.booking("S001", "Dan Berg"), now="04-04 11:00")
    w.run("cancel", "B0002", now="04-04 11:00")
    assert w.cash("04-04")["paid back"] == "0.00"


def test_d_p11_closed_sailing_stays_as_it_is():
    """ADR-0009 and the README: after closing nothing on that sailing changes."""
    w = booked_11(4)
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.refused("sailing", "resize", "S001", "--seats", 6, now="05-01 09:46")


NOTHING_12 = ("0.00", "0.00")


def book_12(w, sailing, name, adults, *more, now="04-01 11:00", account="tidewater"):
    return w.book(sailing, name, adults, 0, 0, None, "--account", account, *more, now=now)


def ada_12():
    """Ada, 2 adults on S001 on the account of tidewater: 25.00."""
    w = world()
    return w, book_12(w, "S001", "Ada Holm", 2)


def ada_and_bo_12():
    """As before, and Bo alone on S004 on the same account: 20.00 more."""
    w, number = ada_12()
    book_12(w, "S004", "Bo Lund", 1)
    return w, number


def owes_12(w, amount, account="tidewater", now="06-30 12:00"):
    """Is this amount in what `account show` prints?"""
    return re.search(rf"(?<![\d.]){re.escape(amount)}(?!\d)", w.ok("account", "show", account, now=now))


def moved_12(w, day):
    """The money that was taken and paid back on a day."""
    cash = w.cash(day)
    return cash["taken"], cash["paid back"]


def test_b_p12_books_without_money_and_adds_up():
    """The sentences: no money is taken, and the account says what the agency owes."""
    w, _ = ada_12()
    assert moved_12(w, "04-01") == NOTHING_12
    assert owes_12(w, "25.00")
    book_12(w, "S004", "Bo Lund", 1)
    assert moved_12(w, "04-01") == NOTHING_12
    assert owes_12(w, "45.00")


def test_b_p12_payment_is_money_of_its_day():
    """The sentences: the agency pays a part of what it owes. The README: the cash report counts money on the day it moved."""
    w, _ = ada_and_bo_12()
    w.ok("account", "pay", "tidewater", "30.00", now="04-05 11:00")
    assert moved_12(w, "04-05") == ("30.00", "0.00")
    assert owes_12(w, "15.00")


def test_b_p12_move_goes_on_the_account():
    """The sentences and the README: the difference between the two fares is due, but on the account and not in money."""
    w, number = ada_and_bo_12()
    w.ok("change", number, "S004", now="04-06 11:00")
    assert moved_12(w, "04-06") == NOTHING_12
    assert owes_12(w, "60.00")


def test_b_p12_late_cancellation_leaves_half_due():
    """The sentences and the README: who cancels 30 hours before the sailing gets half back, so an agency still owes the other half."""
    w, number = ada_12()
    w.ok("cancel", number, now="04-30 04:00")
    assert moved_12(w, "04-30") == NOTHING_12
    assert owes_12(w, "12.50")


def test_b_p12_nothing_due_for_a_sailing_we_cancel():
    """The README: if we cancel the sailing, everybody gets everything back. The sentences: on the account, and not in money."""
    w, _ = ada_and_bo_12()
    w.ok("sailing", "cancel", "S001")
    assert moved_12(w, "04-01") == NOTHING_12
    assert owes_12(w, "20.00")


def test_b_p12_who_does_not_show_up_is_due():
    """The README: nothing is given back for somebody who doesn't check in, so the agency owes the fare."""
    w, _ = ada_12()
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    assert owes_12(w, "25.00")


def test_d_p12_owes_the_fare_of_the_day_of_booking():
    """ADR-0005 and the README: a booking keeps the fare it was made at, whatever happens to the fares later."""
    w, _ = ada_12()
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00")
    assert owes_12(w, "25.00")


def test_b_p12_waiting_party_stays_on_the_account():
    """The sentences and the README: a party on the waiting list books too when places come free, and with an account no money is taken then."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    book_12(w, "S001", "Ada Holm", 2, "--wait")
    w.ok("cancel", eva, now="04-05 11:00")
    assert moved_12(w, "04-05") == ("0.00", "-125.00")
    assert owes_12(w, "25.00")


def test_b_p12_cancelled_after_paying_counts_for_the_next():
    """The sentences: a cancellation goes on the account and no money changes hands, so what was paid already counts for later bookings."""
    w, number = ada_12()
    w.ok("account", "pay", "tidewater", "25.00", now="04-05 11:00")
    w.ok("cancel", number, now="04-06 11:00")
    assert moved_12(w, "04-06") == NOTHING_12
    book_12(w, "S002", "Bo Lund", 1, now="04-06 12:00")
    book_12(w, "S002", "Cleo Strand", 2, now="04-06 12:00")
    assert owes_12(w, "12.50")


def test_b_p12_account_survives_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, so they are still on the account, and nothing is money that wasn't."""
    w, number = ada_and_bo_12()
    w.ok("account", "pay", "tidewater", "30.00", now="04-05 11:00")
    w.ok("export", w.top / "out.csv", now="04-05 12:00")
    new = w.all_but_bookings()
    new.ok("import", w.top / "out.csv", now="04-05 12:00")
    assert owes_12(new, "15.00")
    assert moved_12(new, "04-05") == ("30.00", "0.00")
    new.ok("change", number, "S004", now="04-06 11:00")
    assert moved_12(new, "04-06") == NOTHING_12


def test_b_p12_accounts_and_ordinary_bookings_stay_apart():
    """The sentences: an account says what that agency owes. The README: who books without one pays at once and gets money back."""
    w, _ = ada_12()
    book_12(w, "S004", "Bo Lund", 1, account="saltmarsh")
    dan = w.book("S001", "Dan Berg")
    assert moved_12(w, "04-01") == ("12.50", "0.00")
    w.ok("cancel", dan, now="04-10 11:00")
    assert moved_12(w, "04-10") == ("0.00", "-12.50")
    w.ok("account", "pay", "saltmarsh", "5.00", now="04-11 11:00")
    assert owes_12(w, "25.00")
    assert owes_12(w, "15.00", "saltmarsh")
