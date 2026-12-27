from world import world

OLD_CSV = """id,sailing,name,contact,adults,children,infants,vehicle,length,status,rates,payments,booked_at
B0009,S002,Cy,c@example.test,1,0,0,,,booked,adult=1250 child=0 infant=0 vehicle=0 weekend=0,fare@2031-04-01T09:00Z=1250,2031-04-01T09:00Z
"""


def with_fare(amount="9.00"):
    w = world()
    w.ok("fare", "set", "BRN-ULS", "senior", amount)
    return w


def party(adults, seniors, children=0):
    return ["--adults", adults, "--children", children, "--seniors", seniors]


def book(w, sailing, name, adults, seniors, children=0, *more):
    return w.book(sailing, name, adults, children, 0, None, "--seniors", seniors, *more)


def quote(w, sailing, *who):
    return w.ok("quote", sailing, *party(*who)).strip()


def load(w, sailing, day="2031-05-01"):
    """The line of a sailing in the load report."""
    return w.line(sailing, "report", "load", "--from", day, "--to", day)


def restored(w, now="04-03 11:00"):
    """Exported, read into a folder that has only the sailings, and exported again there. Returns both texts and the other folder."""
    first, second, other = w.top / "first.csv", w.top / "second.csv", w.other("sailings")
    w.ok("export", first, now=now)
    other.ok("import", first, now=now)
    other.ok("export", second, now=now)
    return first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8"), other


def test_b_quote():
    """The sentences: seniors have a fare of their own. ADR-0001: the weekend's 10 percent are taken once, of the whole amount."""
    w = with_fare()
    assert quote(w, "S001", 1, 2) == "30.50"
    assert quote(w, "S003", 1, 2) == "33.55"
    assert quote(w, "S001", 0, 1) == "9.00"


def test_b_a_senior_is_an_adult():
    """The sentences: in everything else a senior is an adult. The README: a booking needs at least one adult."""
    w = with_fare()
    assert w.cents(book(w, "S001", "Ada Holm", 0, 1, 1)) == [1525]
    w.refused(*w.booking("S001", "Bo Lund", 0, 1))


def test_d_seniors_take_seats():
    """ADR-0007 and the README: everybody aboard counts as one, whatever they pay, and there are never more people than seats."""
    w = with_fare()
    book(w, "S001", "Ada Holm", 7, 3)
    assert "10/10 people" in load(w, "S001")
    w.refused(*w.booking("S001", "Bo Lund", 1))
    w.refused(*w.booking("S002", "Bo Lund", 8, 0, 0, None, "--seniors", 3))


def test_b_counted_everywhere():
    """The sentences: in everything else a senior is an adult, so also in the manifest, the journal and the free seats."""
    w = with_fare()
    number = book(w, "S001", "Ada Holm", 1, 2)
    assert "1 bookings, 3 people, 0 vehicles" in w.ok("manifest", "S001")
    assert "people=3" in next(x for x in w.journal().splitlines() if number in x)
    assert "7 seats" in w.line("S001", "sailing", "list")


def test_d_route_without_senior_fare():
    """The sentences: without a senior fare they pay what an adult pays. ADR-0005 and the README: a booking keeps the fare it was made at."""
    w = with_fare()
    number = book(w, "S004", "Bo Lund", 0, 2)
    assert w.cents(number) == [4000]
    w.ok("fare", "set", "BRN-TRV", "senior", "15.00")
    assert w.shown(number, "Fare") == "40.00"
    assert quote(w, "S004", 0, 2) == "30.00"


def test_b_move_to_a_cheaper_route():
    """The README: who moves gets back the difference between the two fares, here from two adult fares to two senior fares."""
    w = with_fare()
    number = book(w, "S004", "Bo Lund", 0, 2)
    w.ok("change", number, "S002")
    assert w.cents(number) == [4000, -2200]


def test_b_move_to_a_dearer_route():
    """The README: who moves pays the difference, and the sentences: on the new route a senior pays what an adult pays."""
    w = with_fare()
    number = book(w, "S001", "Ada Holm", 0, 1)
    w.ok("change", number, "S004")
    assert w.cents(number) == [900, 1100]


def test_d_waiting_senior_keeps_the_fare():
    """ADR-0005 and the README: someone on the waiting list pays the fare of the day they joined."""
    w = with_fare()
    first = w.book("S001", "Ada Holm", 10)
    book(w, "S001", "Cleo Strand", 1, 1, 0, "--wait")
    w.ok("fare", "set", "BRN-ULS", "senior", "10.00")
    w.ok("cancel", first)
    assert w.cents("B0002") == [2150]
    assert "2/10 people" in load(w, "S001")


def test_b_export_and_import():
    """The README: an export read into a folder with the same sailings and no bookings gives the same bookings again."""
    w = with_fare()
    number = book(w, "S001", "Ada Holm", 1, 2)
    w.book("S002", "Bo Lund", 2)
    first, second, other = restored(w)
    assert first == second
    assert other.shown(number, "Fare") == "30.50"
    assert "3/10 people" in load(other, "S001")


def test_b_older_files():
    """The README: a data folder from an earlier version goes on working as it is, and older files can still be read."""
    w = world()
    file = w.top / "old.csv"
    file.write_text(OLD_CSV, encoding="utf-8")
    w.ok("import", file)
    assert w.shown("B0009", "Paid") == "12.50"

    w = world()
    w.write("bookings", [{"id": "B0001", "sailing": "S001", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 2, "child": 1, "infant": 0},
                          "vehicle": None, "status": "booked", "rates": {"adult": 1250, "child": 625, "infant": 0, "vehicle": 0, "weekend": 0},
                          "booked_at": "2031-04-01T09:00Z", "payments": [{"at": "2031-04-01T09:00Z", "kind": "fare", "cents": 3125}]}])
    assert w.shown("B0001", "Fare") == "31.25"
    assert "1 bookings, 3 people, 0 vehicles" in w.ok("manifest", "S001")
    w.ok("change", "B0001", "S002")
    w.ok("cancel", "B0001")
    assert w.paid("B0001") == 0


def test_b_show_tells_them_apart():
    """The README: `show` prints everything we keep about a booking. At the same fare only the party differs."""
    w = with_fare("12.50")
    seniors, adults = book(w, "S001", "Ada Holm", 1, 2), w.book("S001", "Ada Holm", 3)
    assert w.ok("show", seniors).splitlines()[1:] != w.ok("show", adults).splitlines()[1:]


def test_b_fare_list():
    """The README: `fare list` prints the fare table, and the sentences put the senior fare into it."""
    w = with_fare()
    lines = w.ok("fare", "list").splitlines()
    assert [x for x in lines if "BRN-ULS" in x and "senior" in x and "9.00" in x], lines


def test_b_waiting_party_of_an_earlier_version():
    """The README: a data folder from an earlier version goes on working as it is."""
    w = with_fare()
    ada = w.book("S001", "Ada Holm", 10)
    w.book("S001", "Bo Lund", 2, 0, 0, None, "--wait")
    entry = w.read("waitlist")[0]
    w.write("waitlist", [{**entry, "party": {"adult": 2, "child": 0, "infant": 0}, "rates": {"adult": 1250, "child": 0, "infant": 0, "vehicle": 0, "weekend": 0}}])
    w.ok("wait", "list", "S001")
    w.ok("cancel", ada)
    assert w.cents("B0002") == [2500]
