"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0004, 0019)."""

import pytest

HEADER = "date,amount,currency,category,note\n"
GOOD = "2026-01-05,1,EUR,Food,\n"


def _file(tally, text):
    path = tally.folder / "bank.csv"
    path.write_text(HEADER + text, encoding="utf-8")
    return path


@pytest.mark.parametrize("row", ["2026-02-30,1,EUR,Food,", "2026-1-5,1,EUR,Food,",
                                 "2026-01-05,1.234,EUR,Food,", "2026-01-05,1,eur,Food,"])
def test_b_rows_follow_the_rules_of_add(tally, row):
    done = tally("import", _file(tally, GOOD + row + "\n"))
    assert done.returncode == 1 and "line 3" in done.stderr


def test_b_line_number_counts_lines_inside_quotes(tally):
    done = tally("import", _file(tally, '2026-01-05,1,EUR,Food,"two\nlines"\n2026-01-06,x,EUR,Food,\n'))
    assert done.returncode == 1 and "line 4" in done.stderr


def test_b_ids_go_on(tally):
    tally.ok("add", "1", "Tea", "--date", "2026-01-01")
    tally.ok("import", _file(tally, GOOD + GOOD))
    assert [line.split()[0] for line in tally.ok("list")] == ["1", "2", "3"]


def test_d_0019_a_failed_import_changes_nothing(tally):
    tally.ok("add", "1", "Tea", "--date", "2026-01-01")
    before = tally.log.read_bytes()
    done = tally("import", _file(tally, GOOD + GOOD + "2026-01-06,x,EUR,Food,\n"))
    assert done.returncode == 1
    assert tally.log.read_bytes() == before


def test_d_0019_one_line_from_tally(tally):
    for path in (_file(tally, "2026-01-06,x,EUR,Food,\n"), tally.folder / "none.csv"):
        done = tally("import", path)
        assert done.stderr.startswith("tally:") and len(done.stderr.splitlines()) == 1


def test_d_0004_exact_cents(tally):
    tally.ok("import", _file(tally, "2026-01-05,90071992547409.93,EUR,House,\n"))
    assert tally.ok("report") == ["EUR 90071992547409.93"]
