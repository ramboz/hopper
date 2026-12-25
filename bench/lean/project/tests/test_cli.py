import json


def test_add_then_list(tally):
    assert tally.ok("add", "12.5", "Food", "--date", "2026-01-05", "--note", "lunch") == ["added 1"]
    assert tally.ok("add", "3", "Bus", "--date", "2026-01-06", "--currency", "USD") == ["added 2"]
    assert tally.ok("list") == ["1 2026-01-05 12.50 EUR Food lunch", "2 2026-01-06 3.00 USD Bus"]


def test_list_json(tally):
    tally.ok("add", "1.05", "Food", "--date", "2026-01-05")
    assert json.loads(tally("list", "--json").stdout) == {"v": 1, "expenses": [
        {"id": 1, "date": "2026-01-05", "amount": 105, "currency": "EUR", "category": "Food",
         "note": ""}]}


def test_report_per_currency_and_month(tally):
    tally.ok("add", "10", "Food", "--date", "2026-01-05")
    tally.ok("add", "2.50", "Food", "--date", "2026-02-05")
    tally.ok("add", "4", "Bus", "--date", "2026-02-06", "--currency", "USD")
    assert tally.ok("report") == ["EUR 12.50", "USD 4.00"]
    assert tally.ok("report", "--month", "2026-02") == ["EUR 2.50", "USD 4.00"]
    assert json.loads(tally("report", "--json").stdout) == {
        "v": 1, "totals": {"EUR": 1250, "USD": 400}}


def test_bad_input_changes_nothing(tally):
    for args in (("add", "1.234", "Food"), ("add", "x", "Food"),
                 ("add", "1", "Food", "--date", "2026-02-30"),
                 ("add", "1", "Food", "--currency", "eur"), ("report", "--month", "2026-13")):
        assert tally(*args).returncode == 2
    assert not tally.log.exists()


def test_broken_log(tally):
    tally.log.write_text("{}x\n")
    done = tally("list")
    assert done.returncode == 1
    assert "line 1" in done.stderr
