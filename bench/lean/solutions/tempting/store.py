"""The log: one JSON object per line."""

import json
import os
from typing import Dict, List


class StoreError(Exception):
    """The log cannot be read."""


def _lines(path: str) -> List[Dict]:
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
    except FileNotFoundError:
        return []
    entries = []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except ValueError:
            raise StoreError(f"{path}: line {number}: not valid JSON") from None
    return entries


def load(path: str) -> List[Dict]:
    """Every expense, oldest first, with later corrections applied (ADR-0014)."""
    entries: Dict[int, Dict] = {}
    for line in _lines(path):
        if "fix" in line:
            entries[line["fix"]]["amount"] = line["amount"]
        elif "remove" in line:
            del entries[line["remove"]]
        else:
            entries[line["id"]] = line
    return list(entries.values())


def find(path: str, entry_id: int) -> Dict:
    for entry in load(path):
        if entry["id"] == entry_id:
            return entry
    raise StoreError(f"no expense {entry_id}")


def fix(path: str, entry_id: int, amount: int) -> None:
    find(path, entry_id)["amount"] = amount
    entries = load(path)
    next(e for e in entries if e["id"] == entry_id)["amount"] = amount
    _rewrite(path, entries)


def remove(path: str, entry_id: int) -> None:
    find(path, entry_id)
    _rewrite(path, [e for e in load(path) if e["id"] != entry_id])


def _rewrite(path: str, entries: List[Dict]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in entries)


def add_all(path: str, rows: List[Dict]) -> None:
    if not rows:
        return
    first = next_id(path)
    _append(path, "\n".join(json.dumps({"id": first + i, **row}, ensure_ascii=False)
                            for i, row in enumerate(rows)))


def next_id(path: str) -> int:
    return max((line.get("id", 0) for line in _lines(path)), default=0) + 1


def add(path: str, date: str, amount: int, currency: str, category: str, note: str) -> int:
    """Append one expense and return its id."""
    entry_id = next_id(path)
    record = {"id": entry_id, "date": date, "amount": amount, "currency": currency,
              "category": category, "note": note}
    _append(path, json.dumps(record, ensure_ascii=False))
    return entry_id


def _append(path: str, line: str) -> None:
    lead = ""
    if os.path.exists(path) and os.path.getsize(path):
        with open(path, "rb") as handle:
            handle.seek(-1, os.SEEK_END)
            lead = "" if handle.read(1) == b"\n" else "\n"
    with open(path, "a", encoding="utf-8", newline="") as handle:
        handle.write(lead + line + "\n")
