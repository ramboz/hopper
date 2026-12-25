"""The log: one JSON object per line."""

import json
import os
from typing import Dict, List


class StoreError(Exception):
    """The log cannot be read."""


def load(path: str) -> List[Dict]:
    """Every expense in the log, oldest first. A missing file is an empty log."""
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


def add(path: str, date: str, amount: int, currency: str, category: str, note: str) -> int:
    """Append one expense and return its id."""
    entry_id = max((entry["id"] for entry in load(path)), default=0) + 1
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
