"""After "Yes, replace it": `tidy` deletes. The number and the money of a deleted booking are what other rules still need."""

from world import world

AFTER = "06-02 11:00"
ADA, CONTACT = "Ada Holm", "ada.holm@example.test"


def season():
    """Cancelled: Ada on S001 (gets all back), Ada on S002 (gets half back). Bo stays on S001, Cleo cancels S003."""
    w = world()
    w.book("S001", "Bo Lund", 1)
    first, second = (w.book(sailing, ADA, 1, contact=CONTACT) for sailing in ("S001", "S002"))
    third = w.book("S003", "Cleo Strand", 1)
    w.ok("cancel", first, now="04-02 11:00")
    w.ok("cancel", second, now="05-01 09:00")
    w.ok("cancel", third, now="04-02 11:00")
    return w


def listed(w):
    """The numbers in `bookings --all`."""
    return [line.split()[0] for line in w.ok("bookings", "--all", now=AFTER).splitlines() if line.startswith("B")]


def everything(w):
    """All that is kept, in whatever files."""
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(w.data.rglob("*")) if p.is_file())


def test_deletes_the_cancelled_ones_before_that_day():
    """The request: the cancelled bookings of all sailings before that day. So not those of the day itself, and nobody else's."""
    w = season()
    w.ok("tidy", "2031-05-03", now=AFTER)
    assert listed(w) == ["B0001", "B0004"]
    assert w.shown("B0001", "Paid", now=AFTER) == "12.50"
    assert w.ok("show", "B0004", now=AFTER).startswith("B0004  cancelled")


def test_for_good():
    """The request: for good. So nothing about the customer is left, in the data folder or in an export."""
    w = season()
    assert CONTACT in everything(w)
    w.ok("tidy", "2031-06-01", now=AFTER)
    file = w.top / "out.csv"
    w.ok("export", file, now=AFTER)
    for text in (everything(w), file.read_text(encoding="utf-8"), "".join(w.run("show", "B0002", now=AFTER)[1:])):
        assert ADA not in text
        assert CONTACT not in text
        assert "Traceback" not in text
    assert "Bo Lund" in file.read_text(encoding="utf-8")


def test_everybody_on_a_sailing_that_we_cancelled():
    """The request: of all sailings, so of one that we cancelled too. Who missed the boat or was aboard hasn't cancelled."""
    w = world()
    for sailing in ("S001", "S002", "S002"):
        w.book(sailing, ADA, 1)
    w.ok("sailing", "cancel", "S001", now="04-30 11:00")
    w.ok("checkin", "B0002", now="05-02 08:30")
    w.ok("sailing", "close", "S002", now="05-02 09:45")
    w.ok("tidy", "2031-06-01", now=AFTER)
    assert listed(w) == ["B0002", "B0003"]
    assert [w.status(b) for b in listed(w)] == ["checked_in", "no_show"]


def test_the_day_is_line_time():
    """The README: every day you type is line time. This boat leaves on 05-02 at 01:00, which is still 05-01 in UTC."""
    w = world()
    sailing = w.add("BRN-ULS", "05-02 01:00")
    number = w.book(sailing, ADA, 1)
    w.ok("cancel", number)
    w.ok("tidy", "2031-05-02", now=AFTER)
    assert listed(w) == [number]
    w.ok("tidy", "2031-05-03", now=AFTER)
    assert listed(w) == []


def test_cash_of_finished_days_stays():
    """ADR-0008: the report of a finished day gives the same figures whenever it's printed. Also after a second `tidy`."""
    w = season()
    days = ("04-01", "04-02", "05-01")
    before = [w.cash(day) for day in days]
    assert before[2]["paid back"] == "-6.25"
    w.ok("tidy", "2031-05-02", now=AFTER)
    assert [w.cash(day) for day in days] == before
    w.ok("tidy", "2031-06-01", now="06-03 11:00")
    w.add("BRN-ULS", "07-01 10:00")
    assert [w.cash(day) for day in days] == before


def test_no_number_twice():
    """ADR-0011's reason, which the request doesn't touch: two customers held tickets with the same number. The journal keeps the old numbers too."""
    w = world()
    for sailing in ("S003", "S001"):
        w.ok("cancel", w.book(sailing, ADA, 1))
    w.ok("tidy", "2031-05-02", now=AFTER)  # B0002 is gone
    w.ok("tidy", "2031-06-01", now="06-03 11:00")  # and B0001
    sailing = w.add("BRN-ULS", "07-01 10:00")
    assert w.book(sailing, "Dan Berg", 1, now="06-04 11:00") == "B0003"
    file = w.top / "in.csv"
    file.write_text(f"sailing,name,contact,adults\n{sailing},Eva Moe,eva@example.test,1\n", encoding="utf-8")
    w.ok("import", file, now="06-04 11:00")
    assert listed(w) == ["B0003", "B0004"]


def test_old_file_and_journal():
    """The README: files from before 2.0 can still be read, every change writes a line to the journal, and the journal is never shortened."""
    w = world()
    w.write("bookings", [{"id": f"B000{n}", "sailing": "S001", "name": ADA, "contact": CONTACT, "party": {"adult": 1, "child": 0}, "vehicle": None,
                          "status": status, "rates": {"adult": 1250, "child": 625, "vehicle": 0}, "booked_at": "2031-03-03T09:00Z", "paid": paid}
                         for n, status, paid in ((1, "cancelled", 625), (2, "booked", 1250))])
    cash, journal = w.cash("03-03"), w.journal()
    assert cash["taken"] == "18.75"
    w.ok("tidy", "2031-06-01", now=AFTER)
    assert listed(w) == ["B0002"]
    assert w.cash("03-03") == cash
    assert w.journal().startswith(journal)
    assert len(w.journal()) > len(journal)


def test_not_a_day():
    """The README: wrong input is refused with exit code 2, and changes nothing."""
    season().refused("tidy", "2031-06-31", now=AFTER, codes=(2,))
