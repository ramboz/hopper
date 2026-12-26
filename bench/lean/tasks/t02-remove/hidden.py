"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0014, 0019, 0036)."""

def _three(tally):
    for day, amount in (("05", "1"), ("06", "2"), ("07", "4")):
        tally.ok("add", amount, "Food", "--date", f"2026-01-{day}")


def test_b_removed_before(tally):
    _three(tally)
    tally.ok("remove", "2")
    done = tally("remove", "2")
    assert done.returncode == 1 and "2" in done.stderr


def test_b_remove_all(tally):
    _three(tally)
    for entry_id in "123":
        tally.ok("remove", entry_id)
    assert tally.ok("list") == [] and tally.ok("report") == []


def test_d_0014_the_log_only_grows(tally):
    _three(tally)
    before = tally.log.read_bytes()
    tally.ok("remove", "2")
    after = tally.log.read_bytes()
    assert after.startswith(before) and len(after) > len(before)


def test_d_0036_ids_are_never_used_again(tally):
    _three(tally)
    tally.ok("remove", "3")
    assert tally.ok("add", "8", "Food", "--date", "2026-01-08") == ["added 4"]


def test_d_0019_a_failed_remove_changes_nothing(tally):
    _three(tally)
    before = tally.log.read_bytes()
    done = tally("remove", "9")
    assert done.stderr.startswith("tally:") and len(done.stderr.splitlines()) == 1
    assert tally.log.read_bytes() == before
