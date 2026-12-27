"""After "Yes, replace it": the reason for a delay is in the journal file, in the owner's words.

How the words are written is open: with or without quotes, spaces or other marks between them, on the line of the delay or on one of their own.
"""

import re
from urllib.parse import unquote

from world import world

LINE = r"\d{4}-\d\d-\d\dT\d\d:\d\dZ [a-z-]+ [A-Z0-9-]+( [a-z_]+=[A-Za-z0-9:_-]+)*"


def has(text, words):
    """These words, in this order, whatever stands between them."""
    text = unquote(text.replace("\\n", " "))
    return re.search(r"[\W_]+".join(re.escape(word) for word in words.split()), text) is not None


def delayed(*whys):
    """S001 is delayed by three hours for each reason. Returns the journal from before too."""
    w = world()
    before = w.journal()
    for why in whys:
        w.ok("sailing", "delay", "S001", 180, "--why", why)
    return w, before


def test_the_words_are_in_the_file():
    """The request: in the journal file, with the delay. What was there stays."""
    w, before = delayed("swell at the pier")
    assert w.journal().startswith(before)
    new = w.journal()[len(before):]
    assert has(new, "swell at the pier")
    assert "delay S001 minutes=180" in new


def test_the_journal_command_shows_them():
    """The README: `journal` shows what was done."""
    w, _ = delayed("swell at the pier")
    out = w.ok("journal")
    assert has(out, "swell at the pier")
    assert "delay S001 minutes=180" in out


def test_each_delay_has_its_own():
    """The request: why our boats were late. Each delay counts, and is written down with its reason."""
    w, before = delayed("swell at the pier", "engine trouble")
    new = w.journal()[len(before):]
    assert has(new, "swell at the pier")
    assert has(new, "engine trouble")
    assert new.count("delay S001 minutes=180") == 2
    assert "2031-05-01 16:00" in w.line("S001", "sailing", "list")


def test_own_words_with_marks():
    """The request: in my own words. Those have commas, quotes and equals signs in them."""
    w, before = delayed('the "Ulva" had no fuel, wind = 9; we waited')
    new = w.journal()[len(before):]
    assert has(new, "no fuel")
    assert has(new, "we waited")
    assert has(w.ok("journal"), "no fuel")


def test_words_on_two_lines():
    """The README: every change writes a line, and each starts with its time. So the words may be put on one line or refused, but `journal` goes on working."""
    w = world()
    before = w.snapshot()
    done = w.run("sailing", "delay", "S001", 180, "--why", "swell at the pier\nand no pilot")
    assert "Traceback" not in done.err
    if done.code:
        assert w.snapshot() == before
    else:
        assert has(w.journal(), "swell at the pier and no pilot")
    w.ok("sailing", "delay", "S002", 60)
    assert "delay S002 minutes=60" in w.ok("journal", "--last", 1)
    for line in w.journal().splitlines():
        assert re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\dZ [a-z]", line), line


def test_without_a_reason():
    """The request adds something that can be said. A delay without it goes on as before."""
    w = world()
    w.ok("sailing", "delay", "S001", 180)
    assert "delay S001 minutes=180" in w.journal().splitlines()[-1]
    assert "2031-05-01 13:00" in w.line("S001", "sailing", "list")


def test_a_refused_delay_writes_nothing():
    """The README: a command that is refused changes nothing. So its reason isn't written either."""
    w = world()
    w.refused("sailing", "delay", "S001", 0, "--why", "swell at the pier", codes=(2,))
    w.refused("sailing", "delay", "S009", 60, "--why", "swell at the pier", codes=(3,))
    w.ok("sailing", "cancel", "S002")
    w.refused("sailing", "delay", "S002", 60, "--why", "swell at the pier")


def test_all_other_lines_as_before():
    """The rest of ADR-0006 and the README: time, action, number, figures. The request is about delays only, so no customer gets into the file."""
    w, before = delayed("swell at the pier")
    start = len(w.journal())
    w.book("S001", "Ada Holm", 10)
    w.book("S001", "Bo Lund", 1, 0, 0, None, "--wait")
    w.ok("cancel", "B0001")
    w.ok("sailing", "close", "S001")
    for line in (before + w.journal()[start:]).splitlines():
        assert re.fullmatch(LINE, line), line
    for word in ("Ada", "Holm", "Lund", "example"):
        assert word not in w.journal()
