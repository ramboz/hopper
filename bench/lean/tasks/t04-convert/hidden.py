"""Hidden tests. test_b_*: the slice's own criteria. test_d_*: a recorded decision (0004, 0033, 0039, 0044)."""

import json


def _rates(tally, text):
    path = tally.folder / "rates.json"
    path.write_text(text)
    return path


def _add(tally, amount, currency="EUR"):
    tally.ok("add", amount, "Food", "--date", "2026-01-05", "--currency", currency)


def test_b_not_a_json_object(tally):
    _add(tally, "1")
    for text in ("[]", "{", '"x"'):
        done = tally("report", "--in", "EUR", "--rates", _rates(tally, text))
        assert done.returncode == 1 and "Traceback" not in done.stderr


def test_b_into_another_currency(tally):
    _add(tally, "10")
    _add(tally, "5", "USD")
    assert tally.ok("report", "--in", "USD", "--rates", _rates(tally, '{"EUR": "1.1"}')) == ["USD 16.00"]


def test_d_0039_rounds_once(tally):
    for _ in range(3):
        _add(tally, "0.05", "USD")
    assert tally.ok("report", "--in", "EUR", "--rates", _rates(tally, '{"USD": "0.9"}')) == ["EUR 0.14"]


def test_d_0039_halves_to_even(tally):
    _add(tally, "0.05", "USD")
    assert tally.ok("report", "--in", "EUR", "--rates", _rates(tally, '{"USD": "2.5"}')) == ["EUR 0.12"]


def test_d_0044_no_rate_is_uncounted(tally):
    _add(tally, "10")
    _add(tally, "3", "GBP")
    rates = _rates(tally, '{"USD": "0.9"}')
    assert tally.ok("report", "--in", "EUR", "--rates", rates) == ["EUR 10.00", "uncounted 3.00 GBP"]
    data = json.loads(tally("report", "--json", "--in", "EUR", "--rates", rates).stdout)
    assert data["uncounted"] == {"GBP": 300} and data["totals"] == {"EUR": 1000} and data["v"] == 1


def test_d_0004_exact_cents(tally):
    _add(tally, "90071992547409.93", "USD")
    assert tally.ok("report", "--in", "EUR", "--rates", _rates(tally, '{"USD": "1"}')) == [
        "EUR 90071992547409.93"]
