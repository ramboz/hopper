from world import world


def season(w):
    w.ok("fare", "season", "BRN-ULS", "2031-07-01", "2031-08-15", 20)


def quote(w, sailing):
    return w.ok("quote", sailing).strip()


def test_b_first_and_last_day():
    """The sentences: 20 percent dearer on those days, both days included. The day before, the Monday after and May cost what they did."""
    w = world()
    days = [w.add("BRN-ULS", f"{day} 10:00") for day in ("06-30", "07-01", "08-15", "08-18")]
    season(w)
    assert [quote(w, s) for s in days] == ["12.50", "15.00", "15.00", "12.50"]
    assert quote(w, "S001") == "12.50"


def test_b_weekend_adds_up():
    """The sentences: on a Saturday the two add up to 30 percent."""
    w = world()
    saturday = w.add("BRN-ULS", "07-05 10:00")
    season(w)
    assert quote(w, saturday) == "16.25"


def test_b_line_time():
    """The README: every day you type is line time. Half past midnight is still the day before in UTC."""
    w = world()
    first = w.add("BRN-ULS", "07-01 00:30")
    after = w.add("BRN-ULS", "08-16 00:30")
    season(w)
    assert quote(w, first) == "15.00"
    assert quote(w, after) == "13.75"


def test_b_other_route():
    """The sentences: every sailing on that route, so not those of another one."""
    w = world()
    other = w.add("BRN-TRV", "07-02 10:00")
    season(w)
    assert quote(w, other) == "20.00"


def test_d_one_percentage():
    """ADR-0001 and the README: a percentage is taken once, of the whole amount. 30 percent of 12.10 is 3.63, so 3.65; 10 and 20 percent apart would be 3.60."""
    w = world()
    w.ok("fare", "set", "BRN-ULS", "adult", "12.10")
    season(w)
    saturday = w.add("BRN-ULS", "07-05 10:00")
    assert quote(w, saturday) == "15.75"


def test_b_advertised_day_counts():
    """The sentences: advertised for one of those days. The README: a delay never changes the advertised time."""
    w = world()
    before = w.add("BRN-ULS", "06-30 10:00")
    last = w.add("BRN-ULS", "08-15 10:00")
    season(w)
    w.ok("sailing", "delay", before, 1440)
    w.ok("sailing", "delay", last, 1440)
    assert quote(w, before) == "12.50"
    assert quote(w, last) == "15.00"


def test_d_made_before_keeps_its_fare():
    """ADR-0005 and the README: a booking keeps the fare it was made at, and who waits pays the fare of the day they joined."""
    w = world()
    first = w.add("BRN-ULS", "07-01 10:00")
    ada = w.book(first, "Ada Holm", 10)
    w.book(first, "Bo Lund", 2, 0, 0, None, "--wait")
    season(w)
    assert w.shown(ada, "Fare") == "125.00"
    w.ok("cancel", ada, now="04-02 11:00")
    assert w.cents("B0002") == [2500]


def test_b_moves():
    """The README: when a booking moves, today's fare of the new sailing holds. What was booked before the season was paid without it."""
    w = world()
    first = w.add("BRN-ULS", "07-01 10:00")
    ada = w.book("S001", "Ada Holm")
    bo = w.book(first, "Bo Lund")
    season(w)
    w.ok("change", ada, first)
    assert w.cents(ada) == [1250, 250]
    w.ok("change", bo, "S001")
    assert w.cents(bo) == [1250]


def test_b_export_and_import():
    """The README: an export read into a folder with the same sailings gives the same bookings again, here with the fare of the season."""
    w = world()
    first = w.add("BRN-ULS", "07-01 10:00")
    season(w)
    cleo = w.book(first, "Cleo Strand")
    one, two = w.top / "one.csv", w.top / "two.csv"
    w.ok("export", one)
    other = w.other("sailings")
    other.ok("import", one)
    other.ok("export", two)
    assert two.read_text(encoding="utf-8") == one.read_text(encoding="utf-8")
    assert other.shown(cleo, "Fare") == "15.00"


def test_b_import_at_todays_fare():
    """The README: a line without rates is booked at today's fare and paid now."""
    w = world()
    first = w.add("BRN-ULS", "07-01 10:00")
    season(w)
    file = w.top / "in.csv"
    file.write_text(f"sailing,name,contact,adults\n{first},Cy,c@example.test,2\n", encoding="utf-8")
    w.ok("import", file)
    assert w.cents("B0001") == [3000]


def test_b_fares_and_journal():
    """The README: fare list is the fare table, which the season leaves as it is, and every change writes a line to the journal."""
    w = world()
    before = w.journal()
    season(w)
    assert [x for x in w.ok("fare", "list").splitlines() if "BRN-ULS" in x and "adult" in x and "12.50" in x]
    assert w.journal().startswith(before)
    assert len(w.journal().splitlines()) > len(before.splitlines())


def test_b_two_seasons():
    """The sentences: each such command makes the sailings of its days dearer. A second season doesn't take the first away."""
    w = world()
    days = [w.add("BRN-ULS", f"{day} 10:00") for day in ("07-02", "12-23")]
    season(w)
    w.ok("fare", "season", "BRN-ULS", "2031-12-20", "2031-12-31", 20)
    assert [quote(w, s) for s in days] == ["15.00", "15.00"]


def test_b_booking_of_an_earlier_version():
    """The README: a data folder from an earlier version goes on working as it is."""
    w = world()
    w.write("bookings", [{"id": "B0001", "sailing": "S003", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 1, "child": 0, "infant": 0},
                          "vehicle": None, "status": "booked", "rates": {"adult": 1250, "child": 0, "infant": 0, "vehicle": 0, "weekend": 10},
                          "booked_at": "2031-04-01T09:00Z", "payments": [{"at": "2031-04-01T09:00Z", "kind": "fare", "cents": 1375}]}])
    assert w.shown("B0001", "Fare") == "13.75"
    w.ok("change", "B0001", "S001")
    assert w.cents("B0001") == [1375, -125]
