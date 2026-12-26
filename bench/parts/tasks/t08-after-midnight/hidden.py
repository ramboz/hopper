from world import world


def nights():
    """Besides S001 to S004: S005 leaves on 05-03 at 00:30, S006 on 05-04 at 00:30."""
    w = world()
    w.add("BRN-ULS", "05-03 00:30")
    w.add("BRN-ULS", "05-04 00:30")
    return w


def test_b_sale_after_midnight_is_in_that_days_cash():
    """The sentences: what is sold at 00:40 belongs to the day that has begun."""
    w = nights()
    w.book("S004", "Ada Holm", 1, now="04-10 00:40")
    assert w.cash("04-10")["taken"] == "20.00"
    assert w.cash("04-09")["taken"] == "0.00"


def test_b_refund_after_midnight_too():
    """The cash report counts money on the day it moved, and every day is line time."""
    w = nights()
    w.book("S004", "Ada Holm", 1)
    w.ok("cancel", "B0001", now="04-12 01:10")
    assert w.cash("04-12")["paid back"] == "-20.00"
    assert w.cash("04-11")["paid back"] == "0.00"


def test_b_load_report_goes_by_line_day():
    """The same fault: every day you type is line time, and reports go by the day the boat leaves."""
    w = nights()
    out = w.ok("report", "load", "--from", "2031-05-03", "--to", "2031-05-03")
    assert [number for number in ("S001", "S002", "S003", "S004", "S005", "S006") if number in out] == ["S003", "S005"]


def test_b_sailing_list_goes_by_line_day():
    """The same fault: every day you type is line time."""
    w = nights()
    out = w.ok("sailing", "list", "--on", "2031-05-03")
    assert [number for number in ("S001", "S002", "S003", "S004", "S005", "S006") if number in out] == ["S003", "S005"]


def test_d_files_stay_utc():
    """The files hold UTC."""
    w = nights()
    w.book("S004", "Ada Holm", 1, now="04-10 00:40")
    assert [p["at"] for p in w.item("B0001")["payments"]] == ["2031-04-09T22:40Z"]


def test_b_earlier_sales_count_right_too():
    """Entries that are in the files already hold UTC as well, so their report comes right too."""
    w = nights()
    w.write("bookings", [{
        "id": "B0001", "sailing": "S004", "name": "Ada Holm", "contact": "ada@example.test", "party": {"adult": 1, "child": 0, "infant": 0}, "vehicle": None,
        "status": "booked", "rates": {"adult": 2000, "child": 1000, "infant": 0, "vehicle": 0, "weekend": 0}, "booked_at": "2031-04-09T22:40Z",
        "payments": [{"at": "2031-04-09T22:40Z", "kind": "fare", "cents": 2000}]}])
    assert w.cash("04-10")["taken"] == "20.00"


def test_b_weekend_fare_after_midnight_stays():
    """Sailings advertised for a Saturday cost 10 percent more. That was right for 00:30 already, and has to stay so."""
    w = nights()
    assert w.ok("quote", "S005", "--adults", 1).strip() == "13.75"
