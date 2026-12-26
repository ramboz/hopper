import unittest

from skerry import base
from tests.helpers import Case


class Basics(unittest.TestCase):
    def test_percent_rounds_half_up_to_five_cents(self):
        self.assertEqual(base.percent(625, 10), 65)
        self.assertEqual(base.percent(1875, 10), 190)

    def test_money_parse_and_show(self):
        self.assertEqual(base.parse_money("12.5"), 1250)
        self.assertEqual(base.show_money(-1250), "-12.50")
        for wrong in ("-1", "1.234", "x"):
            with self.assertRaises(base.BadInput):
                base.parse_money(wrong)


class Sailings(Case):
    def test_time_is_stored_utc_and_shown_line_time(self):
        self.assertIn("2031-05-01 10:00", self.ok("sailing", "add", "BRN-ULS", "2031-05-01 10:00", "--seats", 10))
        self.assertEqual(self.files()["sailings"][0]["departs"], "2031-05-01T08:00Z")

    def test_add_and_list_sailings_in_order(self):
        for time in ("2031-05-02 10:00", "2031-05-01 10:00"):
            self.ok("sailing", "add", "BRN-ULS", time, "--seats", 10, "--deck", 30)
        self.assertEqual(self.ok("sailing", "list").splitlines(), [
            "S002  2031-05-01 10:00  BRN-ULS  10 seats  30.0 m  open", "S001  2031-05-02 10:00  BRN-ULS  10 seats  30.0 m  open"])

    def test_list_hides_cancelled_sailings(self):
        self.world()
        self.ok("sailing", "cancel", "S001")
        self.assertNotIn("S001", self.ok("sailing", "list"))
        self.assertIn("S001", self.ok("sailing", "list", "--all"))

    def test_delay_moves_leaving_time_only(self):
        self.world()
        self.ok("sailing", "delay", "S001", 180)
        sailing = self.files()["sailings"][0]
        self.assertEqual((sailing["departs"], sailing["advertised"]), ("2031-05-01T11:00Z", "2031-05-01T08:00Z"))

    def test_fare_steps(self):
        self.refused("fare", "set", "BRN-ULS", "adult", "12.52", code=2)

    def test_quote_family_with_car(self):
        self.world()
        self.assertEqual(self.ok("quote", "S001", "--adults", 2, "--children", 1, "--vehicle", "car:4.5"), "59.25\n")

    def test_quote_weekend(self):
        self.world()
        self.assertEqual(self.ok("quote", "S003", "--children", 1), "20.65\n")
