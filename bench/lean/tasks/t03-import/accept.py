"""Acceptance tests for slice 003-01, one per criterion."""

HEADER = "date,amount,currency,category,note\n"


def _file(tally, text):
    path = tally.folder / "bank.csv"
    path.write_text(HEADER + text, encoding="utf-8")
    return path


def test_ac1_rows_become_expenses(tally):
    path = _file(tally, "2026-01-05,12.50,EUR,Food,lunch\n2026-01-06,3,USD,Bus,\n")
    assert tally.ok("import", path) == ["imported 2"]
    assert tally.ok("list") == ["1 2026-01-05 12.50 EUR Food lunch", "2 2026-01-06 3.00 USD Bus"]


def test_ac2_quoted_values(tally):
    tally.ok("import", _file(tally, '2026-01-05,1,EUR,Food,"Tea, cake"\n'))
    assert tally.ok("list") == ["1 2026-01-05 1.00 EUR Food Tea, cake"]


def test_ac3_a_wrong_row(tally):
    done = tally("import", _file(tally, "2026-01-05,1,EUR,Food,\n2026-01-06,x,EUR,Food,\n"))
    assert done.returncode == 1
    assert "line 3" in done.stderr


def test_ac4_no_such_file(tally):
    assert tally("import", tally.folder / "none.csv").returncode == 1


def test_ac5_only_the_header(tally):
    assert tally.ok("import", _file(tally, "")) == ["imported 0"]
