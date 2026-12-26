from world import world

ABOARD = ("booked", "checked_in")


def cancel(w, sailing, *targets, now="04-05 11:00"):
    return w.ok("sailing", "cancel", sailing, "--move-to", *targets, now=now)


def of(w, name):
    """The one booking of this person that isn't cancelled, or None."""
    found = [b for b in w.read("bookings") if b["name"] == name and b["status"] != "cancelled"]
    assert len(found) < 2, found
    return found[0] if found else None


def is_on(w, name, sailing):
    booking = of(w, name)
    return booking is not None and (booking["sailing"], booking["status"]) == (sailing, "booked")


def refunded(w, name):
    """Cancelled, with everything back."""
    booking = next(b for b in w.read("bookings") if b["name"] == name)
    return of(w, name) is None and sum(p["cents"] for p in booking["payments"]) == 0


def waiting(w, sailing, *names):
    """These of the names, in the order of the waiting list."""
    lines = w.ok("wait", "list", sailing, now="04-05 12:00").splitlines()
    return [name for line in lines for name in names if name in line]


def moved(w, day):
    """The money that was taken and paid back on a day."""
    cash = w.cash(day)
    return cash["taken"], cash["paid back"]


def test_b_first_sailing_with_room_or_refund():
    """The sentences: each goes to the first of the sailings with room, for nothing, and who fits nowhere is refunded."""
    w = world()
    w.book("S002", "Eva Moor", 6)
    w.book("S003", "Finn Dahl", 5)
    w.book("S001", "Ada Holm", 3)
    w.book("S001", "Bo Lund", 5)
    w.book("S001", "Cleo Strand", 2)
    cancel(w, "S001", "S002", "S003")
    assert is_on(w, "Ada Holm", "S002")
    assert is_on(w, "Bo Lund", "S003")
    assert refunded(w, "Cleo Strand")
    assert moved(w, "04-05") == ("0.00", "-25.00")


def test_d_keeps_the_agreed_fare():
    """The sentences: nothing to pay and nothing back. ADR-0005 and the README: a booking keeps the fare it was made at, here also on a Saturday."""
    w = world()
    number = w.book("S001", "Bo Lund", 5)
    cancel(w, "S001", "S003")
    assert is_on(w, "Bo Lund", "S003")
    assert w.shown(number, "Fare", now="04-05 12:00") == "62.50"
    assert w.shown(number, "Paid", now="04-05 12:00") == "62.50"


def test_b_later_move_gives_nothing_back_that_was_not_paid():
    """The README: who moves pays or gets back the difference between the two fares. The fare is still that of a weekday, as nothing was paid for the Saturday."""
    w = world()
    number = w.book("S001", "Ada Holm", 2)
    cancel(w, "S001", "S003")
    w.ok("change", number, "S002", now="04-06 11:00")
    assert moved(w, "04-06") == ("0.00", "0.00")
    assert w.paid(number) == 2500


def test_b_checked_in_party_can_check_in_again():
    """The README: check-in is for a sailing, from 3 hours before it leaves. Who had checked in for the cancelled one has yet to do so for the other."""
    w = world()
    number = w.book("S001", "Ada Holm", 2)
    w.ok("checkin", number, now="05-01 08:30")
    cancel(w, "S001", "S002", now="05-01 08:45")
    assert is_on(w, "Ada Holm", "S002")
    w.ok("checkin", number, now="05-02 08:30")


def test_d_nobody_gets_past_a_waiting_list():
    """ADR-0004 and the README: while anybody waits, every free place belongs to the list, so there is no room for others on that sailing."""
    w = world()
    w.book("S002", "Eva Moor", 8)
    w.book("S002", "Gil Rask", 5, 0, 0, None, "--wait")
    w.book("S001", "Ada Holm", 1)
    cancel(w, "S001", "S002", "S003")
    assert is_on(w, "Ada Holm", "S003")
    assert waiting(w, "S002", "Gil Rask", "Ada Holm") == ["Gil Rask"]


def test_b_waiting_parties_get_free_places_at_once():
    """The README: the first party on the list gets the places if all of it fits, in the same command. Here there is room and nobody is ahead of them."""
    w = world()
    big = w.add("BRN-ULS", "05-06 10:00", 40)
    ada = w.book("S001", "Ada Holm", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.book("S001", "Cleo Strand", 3, 0, 0, None, "--wait")
    cancel(w, "S001", big)
    assert is_on(w, "Ada Holm", big)
    assert w.paid(ada) == 12500
    assert is_on(w, "Bo Lund", big)
    assert is_on(w, "Cleo Strand", big)
    assert moved(w, "04-05") == ("62.50", "0.00")


def test_b_waiting_parties_go_to_the_end_of_the_list():
    """The sentences: who waited for the cancelled sailing goes to the end of the other list, also when they have waited for longer."""
    w = world()
    w.book("S002", "Eva Moor", 10)
    w.book("S001", "Fay Dunn", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait", now="04-02 11:00")
    w.book("S002", "Gil Rask", 3, 0, 0, None, "--wait", now="04-03 11:00")
    cancel(w, "S001", "S002", "S003")
    assert waiting(w, "S002", "Bo Lund", "Gil Rask") == ["Gil Rask", "Bo Lund"]
    assert is_on(w, "Fay Dunn", "S003")


def test_d_waiting_party_pays_the_fare_of_the_day_it_joined():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined. That may be the first list or the second, but not the day they get on."""
    w = world()
    eva = w.book("S002", "Eva Moor", 10)
    w.book("S001", "Fay Dunn", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait", now="04-02 11:00")
    w.book("S002", "Gil Rask", 3, 0, 0, None, "--wait", now="04-03 11:00")
    w.ok("fare", "set", "BRN-ULS", "adult", "15.00", now="04-04 11:00")
    cancel(w, "S001", "S002")
    w.ok("fare", "set", "BRN-ULS", "adult", "20.00", now="04-05 18:00")
    w.ok("cancel", eva, now="04-06 11:00")
    assert is_on(w, "Bo Lund", "S002")
    assert w.shown(of(w, "Bo Lund")["id"], "Paid", now="04-06 12:00") in ("25.00", "30.00")


def test_b_goes_by_when_they_booked():
    """The sentences: in the order they booked. A booking that was read from a file has the higher number here, but was made earlier."""
    w = world()
    w.book("S001", "Ada Holm", 3)
    file = w.top / "in.csv"
    file.write_text("sailing,name,contact,adults,booked_at\nS001,Bo Lund,bo@example.test,3,2031-03-20T09:00Z\n", encoding="utf-8")
    w.ok("import", file)
    w.book("S002", "Eva Moor", 7)
    cancel(w, "S001", "S002")
    assert is_on(w, "Bo Lund", "S002")
    assert refunded(w, "Ada Holm")
    assert moved(w, "04-05") == ("0.00", "-37.50")


def test_b_the_deck_counts_too():
    """The README: never more on the deck than its length, and each vehicle takes 0.5 m more. A deck of 5 m has room for one car of 4.5 m."""
    w = world()
    small = w.add("BRN-ULS", "05-07 10:00", 10, "5")
    w.book("S001", "Ada Holm", 1, 0, 0, "car:4.5")
    w.book("S001", "Bo Lund", 1, 0, 0, "car:4.5", now="04-02 11:00")
    cancel(w, "S001", small)
    assert is_on(w, "Ada Holm", small)
    assert refunded(w, "Bo Lund")


def test_b_unknown_sailing_is_refused():
    """The README: exit code 3 for a number that isn't there, and a command that is refused changes nothing."""
    w = world()
    w.book("S001", "Ada Holm", 1)
    w.refused("sailing", "cancel", "S001", "--move-to", "S002", "S009", codes=(3,))


def test_b_journal_names_the_moved_booking():
    """The README: every change writes a line to the journal, with the number."""
    w = world()
    number = w.book("S001", "Ada Holm", 1)
    before = w.journal()
    cancel(w, "S001", "S002")
    assert w.journal().startswith(before)
    assert number in w.journal()[len(before):]


def test_b_nobody_moves_to_a_boat_that_is_about_to_leave():
    """The README: moves are taken until 30 minutes before the boat leaves. Refusing all of it is as good as refunding."""
    w = world()
    w.book("S002", "Ada Holm", 1)
    done = w.run("sailing", "cancel", "S002", "--move-to", "S001", now="05-01 09:50")
    assert done.code == 0 or done.err.startswith("skerry:"), done
    assert not [b for b in w.read("bookings") if b["sailing"] == "S001" and b["status"] in ABOARD]


def test_b_without_the_option_as_before():
    """The sentences and the README: without other sailings everybody is refunded, and the waiting list ends."""
    w = world()
    w.book("S001", "Ada Holm", 10)
    waiter = w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    w.ok("sailing", "cancel", "S001", now="04-05 11:00")
    assert refunded(w, "Ada Holm")
    assert moved(w, "04-05") == ("0.00", "-125.00")
    assert w.status(waiter) == "lapsed"
