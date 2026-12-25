"""Totals over the log."""

from typing import Dict, List, Optional

from . import dates


def in_month(entries: List[Dict], month: Optional[str]) -> List[Dict]:
    if month is None:
        return list(entries)
    first, last = dates.month_bounds(month)
    return [entry for entry in entries if first <= entry["date"] <= last]


def totals(entries: List[Dict]) -> Dict[str, int]:
    """Cents spent per currency, in alphabetical order of the currency."""
    result: Dict[str, int] = {}
    for entry in entries:
        result[entry["currency"]] = result.get(entry["currency"], 0) + entry["amount"]
    return dict(sorted(result.items()))
