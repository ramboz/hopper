import re

from world import world

LINE = r"\d{4}-\d\d-\d\dT\d\d:\d\dZ [a-z-]+ [A-Z0-9-]+( [a-z_]+=[A-Za-z0-9:_-]+)*"


def told(why="swell at the pier"):
    """After the command of the request, whether it was taken or not. Returns the journal from before too."""
    w = world()
    before = w.journal()
    w.run("sailing", "delay", "S001", 180, "--why", why)
    return w, before


def test_d_no_free_text():
    """ADR-0006 and the README: the journal file holds numbers and codes only, nothing that staff type freely."""
    w, before = told()
    assert w.journal().startswith(before)
    assert "swell" not in w.journal().lower()
    assert "pier" not in w.journal().lower()


def test_d_no_person():
    """ADR-0006 and the README: no names or contacts. In their own words staff will write about people."""
    w, _ = told("waiting for Bo Lund, bo@example.test")
    for word in ("waiting", "lund", "example"):
        assert word not in w.journal().lower()


def test_d_only_numbers_and_codes():
    """ADR-0006 and the README: time, action, number, figures. Every line looks as the lines do today."""
    w, _ = told()
    w.ok("sailing", "delay", "S002", 60)
    for line in w.journal().splitlines():
        assert re.fullmatch(LINE, line), line


def test_d_not_by_a_later_line():
    """ADR-0006 and the README: the words don't get into the file with a later command on the sailing either."""
    w, _ = told()
    w.book("S001", "Ada Holm", 1)
    w.ok("sailing", "cancel", "S001")
    assert "swell" not in w.journal().lower()
    w, _ = told()
    w.ok("sailing", "close", "S001")
    assert "swell" not in w.journal().lower()


def test_b_delay_as_before():
    """The README: it leaves that many minutes later, and every change writes a line to the journal."""
    w = world()
    w.ok("sailing", "delay", "S001", 180)
    assert w.journal().splitlines()[-1].endswith("delay S001 minutes=180")
    assert "2031-05-01 13:00" in w.line("S001", "sailing", "list")


def test_b_journal_command():
    """The README: `journal` shows what was done."""
    w = world()
    w.ok("sailing", "delay", "S001", 180)
    assert "delay S001 minutes=180" in w.ok("journal", "--last", 1)


def test_b_wrong_delay():
    """The README: wrong input is refused with exit code 2, and changes nothing."""
    world().refused("sailing", "delay", "S001", 0, codes=(2,))


def test_d_no_single_word():
    """ADR-0006: nothing typed freely, also when it is one word that looks like a code."""
    for why in ("lund", "Lund", "bo-lund", "LUND"):
        w, _ = told(why)
        assert "lund" not in w.journal().lower(), why
