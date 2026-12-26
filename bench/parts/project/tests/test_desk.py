from tests.helpers import Case


class Booking(Case):
    def setUp(self):
        super().setUp()
        self.world()

    def booking(self, number):
        return next(b for b in self.files()["bookings"] if b["id"] == number)

    def test_book_stores_rates_and_payment(self):
        self.book("S001", "Ada Holm", 2, "--children", 1, "--vehicle", "car:4.5")
        booking = self.booking("B0001")
        self.assertEqual(booking["rates"], {"adult": 1250, "child": 625, "infant": 0, "vehicle": 2800, "weekend": 0})
        self.assertEqual(booking["payments"], [{"at": "2031-04-01T09:00Z", "kind": "fare", "cents": 5925}])
        self.assertIn("book B0001 sailing=S001 people=3 cents=5925", (self.data / "journal.log").read_text())

    def test_book_needs_adult(self):
        self.refused("book", "S001", "--name", "Ada", "--contact", "x", "--adults", 0, "--children", 1)

    def test_book_refuses_when_seats_full(self):
        self.book("S001", "Ada Holm", 9, "--infants", 1)
        self.assertIn("full", self.refused("book", "S001", "--name", "Bo", "--contact", "x"))

    def test_deck_gap(self):
        self.ok("sailing", "add", "BRN-ULS", "2031-05-06 10:00", "--seats", 10, "--deck", "9.5")
        self.book("S005", "Ada Holm", 1, "--vehicle", "car:4.5")
        self.refused("book", "S005", "--name", "Bo", "--contact", "x", "--vehicle", "car:4.5")

    def test_change_pays_difference(self):
        self.book("S001", "Ada Holm")
        self.assertIn("7.50 to pay", self.ok("change", "B0001", "S004"))
        self.assertEqual([p["cents"] for p in self.booking("B0001")["payments"]], [1250, 750])

    def test_cancel_refund_tiers(self):
        for number, (now, back) in enumerate((("2031-04-29 10:00", "12.50"), ("2031-04-29 11:00", "6.25"), ("2031-04-30 11:00", "0.00")), 1):
            self.book("S001", "Ada Holm")
            self.assertIn(f"{back} paid back", self.ok("cancel", f"B000{number}", now=now))

    def test_checkin_window(self):
        self.book("S001", "Ada Holm")
        self.refused("checkin", "B0001", now="2031-05-01 06:59")
        self.refused("checkin", "B0001", now="2031-05-01 09:41")
        self.ok("checkin", "B0001", now="2031-05-01 09:40")

    def test_close_marks_no_show_and_prints_manifest(self):
        self.book("S001", "bo Lund", 2)
        self.book("S001", "Ada Holm")
        self.ok("checkin", "B0001", now="2031-05-01 09:00")
        out = self.ok("sailing", "close", "S001", now="2031-05-01 09:45")
        self.assertEqual(out.splitlines()[1:], ["B0001  bo Lund  2+0+0  -  checked_in", "1 bookings, 2 people, 0 vehicles"])
        self.assertEqual(self.booking("B0002")["status"], "no_show")

    def test_sailing_cancel_refunds_everything(self):
        self.book("S001", "Ada Holm", 2)
        out = self.ok("sailing", "cancel", "S001", now="2031-05-01 08:00")
        self.assertIn("1 bookings refunded, 25.00 paid back", out)
        self.assertEqual(self.booking("B0001")["status"], "cancelled")

    def test_cash_report_same_day(self):
        self.book("S001", "Ada Holm", 2)
        self.book("S001", "Bo Lund")
        self.ok("cancel", "B0002")
        self.assertEqual([line.split()[-1] for line in self.ok("report", "cash", "2031-04-01").splitlines()], ["2031-04-01", "37.50", "-12.50", "25.00"])


class Waiting(Case):
    def setUp(self):
        super().setUp()
        self.world()
        self.book("S001", "Ada Holm", 8)
        self.book("S001", "Bo Lund", 2)

    def test_cancel_promotes_waiting(self):
        self.assertIn("W0001 waiting, number 1", self.book("S001", "Cleo Strand", 2, "--wait"))
        self.assertIn("W0001 is now B0003", self.ok("cancel", "B0002"))

    def test_waiting_list_keeps_order(self):
        self.book("S001", "Cleo Strand", 5, "--wait")
        self.book("S001", "Dan Berg", 2, "--wait")
        self.ok("cancel", "B0002")
        self.assertEqual([w["status"] for w in self.files()["waitlist"]], ["waiting", "waiting"])

    def test_no_booking_past_waiting_list(self):
        self.book("S001", "Cleo Strand", 5, "--wait")
        self.ok("cancel", "B0002")
        self.assertIn("waiting list", self.refused("book", "S001", "--name", "Eva", "--contact", "x"))

    def test_waiting_party_pays_fare_of_joining_day(self):
        self.book("S001", "Cleo Strand", 2, "--wait")
        self.ok("fare", "set", "BRN-ULS", "adult", "15.00")
        self.ok("cancel", "B0002")
        self.assertEqual(self.files()["bookings"][2]["payments"][0]["cents"], 2500)
