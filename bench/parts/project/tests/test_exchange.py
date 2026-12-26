from tests.helpers import Case


class Exchange(Case):
    def setUp(self):
        super().setUp()
        self.world()
        self.file = self.folder / "bookings.csv"

    def test_export_import_round_trip(self):
        self.book("S001", "Ada Holm", 2, "--children", 1, "--vehicle", "car:4.5")
        self.book("S003", "Holm, Bo")
        self.ok("change", "B0002", "S004")
        self.ok("cancel", "B0001")
        self.assertEqual(self.ok("export", self.file), "2 bookings written\n")
        other = self.folder / "other"
        other.mkdir()
        (other / "sailings.json").write_text((self.data / "sailings.json").read_text())
        self.assertEqual(self.ok("import", self.file, data=other), "2 bookings read\n")
        self.assertEqual(self.files(other)["bookings"], self.files()["bookings"])

    def test_import_bad_line_writes_nothing(self):
        self.file.write_text("sailing,name,contact,adults\nS001,Ada Holm,x,2\nS009,Bo Lund,x,1\n")
        self.assertIn("line 3", self.refused("import", self.file))
        self.assertEqual(self.files()["bookings"], [])
