import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from skerry import cli, store

NOW = "2031-04-01 11:00"


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.data = self.folder / "data"

    def run_(self, *args, now=NOW, data=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["--data", str(data or self.data), "--now", now, *map(str, args)])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args, **options):
        code, out, err = self.run_(*args, **options)
        self.assertEqual((code, err), (0, ""))
        return out

    def refused(self, *args, code=1, **options):
        got, _, err = self.run_(*args, **options)
        self.assertEqual(got, code, err)
        self.assertTrue(err.startswith("skerry: "), err)
        return err

    def files(self, data=None):
        return store.load(data or self.data)

    def world(self):
        """Three sailings to Uls, Thursday to Saturday, and one to Trv."""
        for day in ("01", "02", "03"):
            self.ok("sailing", "add", "BRN-ULS", f"2031-05-{day} 10:00", "--seats", 10, "--deck", 30)
        self.ok("sailing", "add", "BRN-TRV", "2031-05-05 10:00", "--seats", 40, "--deck", 60)
        for route, table in (("BRN-ULS", {"adult": "12.50", "child": "6.25", "bike": "3.00", "car": "28.00", "van": "39.00"}),
                             ("BRN-TRV", {"adult": "20.00", "child": "10.00", "bike": "5.00", "car": "45.00", "van": "60.00"})):
            for kind, amount in table.items():
                self.ok("fare", "set", route, kind, amount)

    def book(self, sailing, name, adults=1, *more, **options):
        return self.ok("book", sailing, "--name", name, "--contact", "x@example.test", "--adults", adults, *more, **options)
