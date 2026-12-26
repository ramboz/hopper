import re

from world import world

ASK, FREED = "04-02 11:00", "04-03 11:00"


def ada(on="S001", adults=1):
    """B0001 is Ada's, 04-01 at 11:00."""
    w = world()
    assert w.book(on, "Ada Holm", adults) == "B0001"
    return w


def ask(w, sailing="S002", number="B0001"):
    w.ok("change", number, sailing, "--wait", now=ASK)


def standard():
    """Ada has 2 places on S001 and waits for S002, where Eva has all 10. Returns also Eva's number."""
    w = ada(adults=2)
    eva = w.book("S002", "Eva Moor", 10)
    ask(w)
    return w, eva


def active(w, name):
    """The sailings on which this person has a booking that isn't cancelled."""
    return [b["sailing"] for b in w.read("bookings") if b["name"] == name and b["status"] != "cancelled"]


def waits(w, sailing, name="Ada Holm", now=ASK):
    return name in w.ok("wait", "list", sailing, now=now)


def test_b_keeps_the_old_place_while_waiting():
    """The sentences: they're on the list for S002 and keep the place they have, so no money moves either."""
    w, _ = standard()
    assert active(w, "Ada Holm") == ["S001"]
    assert len(w.cents("B0001")) == 1
    assert waits(w, "S002")


def test_b_moves_when_a_place_comes_free():
    """The sentences: they keep the old place until they get the new one, so afterwards it is free."""
    w, eva = standard()
    w.ok("cancel", eva, now=FREED)
    assert w.item("B0001")["sailing"] == "S002"
    assert active(w, "Ada Holm") == ["S002"]
    assert not waits(w, "S002", now=FREED)
    assert re.search(r"\b0/10\b", w.line("S001", "report", "load", "--from", "2031-05-01", "--to", "2031-05-01", now=FREED))


def test_d_pays_the_fare_of_the_day_they_asked():
    """The sentences and ADR-0005: the fare of the day they asked holds, also when it has gone up since."""
    w = ada()
    eva = w.book("S004", "Eva Moor", 40)
    ask(w, "S004")
    w.ok("fare", "set", "BRN-TRV", "adult", "25.00", now="04-02 12:00")
    w.ok("cancel", eva, now=FREED)
    assert w.cents("B0001")[-1] == 750
    assert w.shown("B0001", "Fare", now=FREED) == "20.00"
    assert w.shown("B0001", "Paid", now=FREED) == "20.00"


def test_b_the_old_place_goes_to_the_list_there():
    """The README: the first party on a list gets its places in the same command that frees them, so also those that Ada leaves."""
    w = ada(adults=2)
    w.book("S001", "Fay Winter", 8)
    eva = w.book("S002", "Eva Moor", 10)
    ask(w)
    w.book("S001", "Cleo Strand", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("cancel", eva, now=FREED)
    assert active(w, "Ada Holm") == ["S002"]
    assert active(w, "Cleo Strand") == ["S001"]


def test_b_places_go_on_from_list_to_list():
    """The README: the first party gets its places in the same command that frees them, however many moves are between."""
    w = ada(adults=2)
    w.book("S001", "Fay Winter", 8)
    eva = w.book("S002", "Eva Moor", 10)
    cleo = w.book("S003", "Cleo Strand", 2)
    w.book("S003", "Gil Stone", 8)
    ask(w)
    ask(w, "S001", cleo)
    w.book("S003", "Dan Berg", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("cancel", eva, now=FREED)
    assert active(w, "Ada Holm") == ["S002"]
    assert active(w, "Cleo Strand") == ["S001"]
    assert w.cents(cleo)[-1] == -250
    assert active(w, "Dan Berg") == ["S003"]


def test_b_cancelling_lets_the_next_party_on():
    """The README: when the party ahead is gone, the next one is first and gets the free places in the same command."""
    w = ada(adults=5)
    w.book("S002", "Eva Moor", 8)
    ask(w)
    w.book("S002", "Cleo Strand", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("cancel", "B0001", now=FREED)
    assert active(w, "Cleo Strand") == ["S002"]


def test_b_a_cancelled_booking_stays_cancelled():
    """The README: only a booking with the status `booked` can be moved."""
    w, eva = standard()
    w.ok("cancel", "B0001", now=FREED)
    w.ok("cancel", eva, now=FREED)
    assert w.status("B0001") == "cancelled"
    assert w.shown("B0001", "Paid", now=FREED) == "0.00"
    assert re.search(r"\b0 people", w.ok("manifest", "S002", now=FREED))


def test_b_who_has_checked_in_stays_and_the_next_moves_up():
    """The README: only a booking with the status `booked` can be moved, and the first party that can still come gets the places."""
    w, eva = standard()
    w.book("S002", "Cleo Strand", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("checkin", "B0001", now="05-01 08:30")
    w.ok("cancel", eva, now="05-01 09:00")
    assert w.status("B0001") == "checked_in"
    assert w.item("B0001")["sailing"] == "S001"
    assert len(w.cents("B0001")) == 1
    assert active(w, "Cleo Strand") == ["S002"]


def test_b_no_move_after_their_boat_has_left():
    """The README: nothing changes any more on a sailing that is closed, and the first party that can still come gets the places."""
    w, eva = standard()
    w.book("S002", "Cleo Strand", 2, 0, 0, None, "--wait", now=ASK)
    w.ok("sailing", "close", "S001", now="05-01 09:45")
    w.ok("cancel", eva, now="05-01 12:00")
    assert w.item("B0001")["sailing"] == "S001"
    assert len(w.cents("B0001")) == 1
    assert active(w, "Cleo Strand") == ["S002"]


def test_b_gets_back_what_is_cheaper():
    """The sentences: they pay or get back the difference."""
    w = ada("S004")
    eva = w.book("S001", "Eva Moor", 10)
    ask(w, "S001")
    w.ok("cancel", eva, now=FREED)
    assert w.cents("B0001")[-1] == -750


def test_b_moves_at_once_when_there_is_a_place():
    """The sentences: they go on the list only if there's no place."""
    w = ada(adults=2)
    ask(w)
    assert active(w, "Ada Holm") == ["S002"]
    assert not waits(w, "S002")


def test_d_joins_behind_those_who_wait():
    """ADR-0004: while anybody waits, nobody else gets on, though two places are free."""
    w = ada(adults=2)
    w.book("S002", "Eva Moor", 8)
    w.book("S002", "Cleo Strand", 5, 0, 0, None, "--wait")
    ask(w)
    assert active(w, "Ada Holm") == ["S001"]
    lines = w.ok("wait", "list", "S002", now=ASK).splitlines()
    assert [name for x in lines for name in ("Cleo Strand", "Ada Holm") if name in x] == ["Cleo Strand", "Ada Holm"]


def test_b_nothing_changes_when_the_better_sailing_is_cancelled():
    """The sentences: they keep the place they have until they get the new one."""
    w, _ = standard()
    before = w.item("B0001")
    w.ok("sailing", "cancel", "S002", now=FREED)
    after = w.item("B0001")
    assert [after[k] for k in ("sailing", "status", "payments")] == [before[k] for k in ("sailing", "status", "payments")]
    assert (after["sailing"], after["status"]) == ("S001", "booked")


def test_b_an_old_waiting_list_goes_on_working():
    """The README: a data folder from an earlier version goes on working as it is."""
    w = world()
    eva = w.book("S001", "Eva Moor", 10)
    w.write("waitlist", [{"id": "W0001", "sailing": "S001", "name": "Cleo Strand", "contact": "cleo@example.test", "party": {"adult": 2, "child": 0, "infant": 0},
                          "vehicle": None, "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0}, "joined_at": "2031-04-01T09:00Z",
                          "status": "waiting", "booking": None}])
    assert waits(w, "S001", "Cleo Strand")
    w.ok("cancel", eva, now=FREED)
    assert active(w, "Cleo Strand") == ["S001"]
    assert not waits(w, "S001", "Cleo Strand", now=FREED)
