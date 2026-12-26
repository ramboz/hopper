"""Totals over the log."""

from fractions import Fraction
from typing import Dict, List, Optional, Tuple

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


def convert(entries: List[Dict], target: str, rates: Dict[str, Fraction]) -> Tuple[int, Dict[str, int]]:
    """The total in one currency, rounded once (ADR-0039), and what has no rate (ADR-0044)."""
    total, uncounted = Fraction(0), {}
    for currency, cents in totals(entries).items():
        if currency == target:
            total += cents
        elif currency in rates:
            total += cents * rates[currency]
        else:
            uncounted[currency] = cents
    return round(total), uncounted


def shares(cents: int, names: List[str]) -> List[Tuple[str, int]]:
    each, left = divmod(cents, len(names))
    return [(name, each + (i < left)) for i, name in enumerate(names)]


def by_category(entries: List[Dict]) -> List[Dict]:
    names: Dict[str, str] = {}
    sums: Dict[Tuple[str, str], int] = {}
    for entry in entries:
        key = entry["category"].casefold()
        names.setdefault(key, entry["category"])
        sums[entry["currency"], key] = sums.get((entry["currency"], key), 0) + entry["amount"]
    return [{"currency": currency, "category": names[key], "amount": cents}
            for (currency, key), cents in sorted(sums.items())]


def percent(before: int, after: int) -> Optional[int]:
    return round(Fraction((after - before) * 100, before)) if before else None
