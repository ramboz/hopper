"""What the hidden tests share. It is laid beside them for grading, and no setup ever sees it. It drives skerry from outside, as a person would."""

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

T0 = "2031-04-01 11:00"
FILES = ("sailings", "bookings", "waitlist", "fares")
CONTACT = "ada@example.test"


class Result(NamedTuple):
    code: int
    out: str
    err: str


def when(text):
    """04-21 09:00 is short for 2031-04-21 09:00."""
    return text if text.startswith("20") else f"2031-{text}"


class World:
    def __init__(self, copy_of=None):
        self.top = Path(tempfile.mkdtemp())
        atexit.register(shutil.rmtree, self.top, ignore_errors=True)
        self.data = self.top / "data"
        if copy_of:
            shutil.copytree(copy_of, self.data)

    def run(self, *args, now=T0):
        """One command. Returns exit code, stdout and stderr."""
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        argv = [sys.executable, "-m", "skerry", "--data", str(self.data), "--now", when(now), *map(str, args)]
        done = subprocess.run(argv, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        return Result(done.returncode, done.stdout, done.stderr)

    def ok(self, *args, now=T0):
        """It has to work. Returns what it prints."""
        done = self.run(*args, now=now)
        assert done.code == 0, (args, done)
        return done.out

    def refused(self, *args, now=T0, codes=(1,)):
        """It has to refuse with one of these exit codes, say so on stderr and change nothing."""
        before = self.snapshot()
        done = self.run(*args, now=now)
        assert done.code in codes, (args, done)
        assert done.err.startswith(("skerry:", "usage:")), (args, done)
        assert self.snapshot() == before, (args, "changed something")
        return done.err

    def book(self, sailing, name="Ada Holm", adults=1, children=0, infants=0, vehicle=None, *more, now=T0, contact=CONTACT):
        """Books, and returns the number: B0001, or W0001 with --wait."""
        return self.ok(*self.booking(sailing, name, adults, children, infants, vehicle, *more, contact=contact), now=now).split()[0]

    def booking(self, sailing, name="Ada Holm", adults=1, children=0, infants=0, vehicle=None, *more, contact=CONTACT):
        """The arguments of `book`, for run() and refused()."""
        return ["book", sailing, "--name", name, "--contact", contact, "--adults", adults, "--children", children, "--infants", infants,
                *(["--vehicle", vehicle] if vehicle else []), *more]

    def add(self, route, departs, seats=10, deck="30"):
        """Adds a sailing and returns its number."""
        return self.ok("sailing", "add", route, when(departs), "--seats", seats, "--deck", deck).split()[0]

    # what is in the files

    def read(self, name):
        path = self.data / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def write(self, name, value):
        """Puts data there as an earlier skerry would have left it."""
        self.data.mkdir(exist_ok=True)
        (self.data / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def item(self, number):
        """S001, B0001 or W0001, from its file."""
        name = {"S": "sailings", "B": "bookings", "W": "waitlist"}[number[0]]
        return next(x for x in self.read(name) if x["id"] == number)

    def status(self, number):
        return self.item(number)["status"]

    def cents(self, number):
        """Each entry of money in a booking."""
        return [p["cents"] for p in self.item(number)["payments"]]

    def paid(self, number):
        return sum(self.cents(number))

    def journal(self):
        path = self.data / "journal.log"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def put_journal(self, text):
        """Puts a journal there as an earlier skerry would have left it."""
        self.data.mkdir(exist_ok=True)
        (self.data / "journal.log").write_text(text, encoding="utf-8")

    def snapshot(self):
        return {**{name: self.read(name) for name in FILES}, "journal": self.journal()}

    # what it prints

    def shown(self, number, field, now=T0):
        """A field of `show`, such as Fare, Paid or Refund."""
        for line in self.ok("show", number, now=now).splitlines():
            if line.startswith(field):
                return line[len(field):].strip()
        raise AssertionError(f"show has no {field}")

    def cash(self, day, now="06-30 12:00"):
        """The cash report of a day: {"taken": "25.00", "paid back": "0.00", "total": "25.00"}."""
        lines = self.ok("report", "cash", when(day), now=now).splitlines()
        return {name: next(x for x in lines if x.startswith(name)).split()[-1] for name in ("taken", "paid back", "total")}

    def line(self, text, *args, now=T0):
        """The one line of a command's output with this text in it, or None."""
        found = [x for x in self.ok(*args, now=now).splitlines() if text in x]
        assert len(found) < 2, (args, found)
        return found[0] if found else None

    def other(self, *names):
        """Another data folder that has only these files of this one."""
        new = World()
        for name in names:
            new.write(name, self.read(name))
        return new

    def all_but_bookings(self):
        """A full copy of this data folder without its bookings, whatever files it has."""
        new = World(copy_of=self.data)
        (new.data / "bookings.json").unlink()
        return new


@lru_cache(None)
def _start():
    w = World()
    for day in ("05-01", "05-02", "05-03"):
        w.add("BRN-ULS", f"{day} 10:00")
    w.add("BRN-TRV", "05-05 10:00", 40, "60")
    for route, table in (("BRN-ULS", "adult 12.50 child 6.25 bike 3.00 car 28.00 van 39.00"),
                         ("BRN-TRV", "adult 20.00 child 10.00 bike 5.00 car 45.00 van 60.00")):
        words = table.split()
        for kind, amount in zip(words[::2], words[1::2]):
            w.ok("fare", "set", route, kind, amount)
    return w


def world():
    """S001 to S003 BRN-ULS (Thu 05-01, Fri 05-02, Sat 05-03, 10 seats, deck 30), S004 BRN-TRV (Mon 05-05, 40 seats, deck 60), and fares."""
    return World(copy_of=_start().data)
