"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0014, 0019)."""

def _two(tally):
    tally.ok("add", "90", "Food", "--date", "2026-01-05", "--note", "lunch")
    tally.ok("add", "3", "Bus", "--date", "2026-01-06", "--currency", "USD")


def test_b_next_id_after_a_fix(tally):
    _two(tally)
    tally.ok("fix", "1", "9")
    assert tally.ok("add", "1", "Tea", "--date", "2026-01-07") == ["added 3"]
    assert len(tally.ok("list")) == 3


def test_b_month_and_currency_kept(tally):
    _two(tally)
    tally.ok("fix", "2", "4.25")
    assert tally.ok("report", "--month", "2026-01") == ["EUR 90.00", "USD 4.25"]


def test_d_0014_the_log_only_grows(tally):
    _two(tally)
    before = tally.log.read_bytes()
    tally.ok("fix", "1", "9")
    tally.ok("fix", "1", "9.50")
    after = tally.log.read_bytes()
    assert after.startswith(before) and len(after) > len(before)


def test_d_0019_a_failed_fix_changes_nothing(tally):
    _two(tally)
    before = tally.log.read_bytes()
    done = tally("fix", "7", "9")
    assert done.returncode == 1 and done.stderr.startswith("tally:")
    assert len(done.stderr.splitlines()) == 1
    assert tally.log.read_bytes() == before
