"""Command line: `python3 -m tally COMMAND`. The log is $TALLY_FILE, else ./tally.jsonl."""

import argparse
import json
import os
import re
import sys
from typing import List, Optional

from . import dates, money, report, store


def _checked(parse):
    def convert(text: str):
        try:
            return parse(text)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from None
    return convert


def _currency(text: str) -> str:
    if not re.match(r"^[A-Z]{3}$", text):
        raise ValueError(f"not a currency code: {text!r}")
    return text


def _month(text: str) -> str:
    dates.month_bounds(text)
    return text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tally", description="A small expense log.")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="log an expense")
    add.add_argument("amount", type=_checked(money.parse))
    add.add_argument("category")
    add.add_argument("--date", type=_checked(dates.parse_day), help="YYYY-MM-DD (default: today)")
    add.add_argument("--currency", type=_checked(_currency), default="EUR")
    add.add_argument("--note", default="")

    listing = commands.add_parser("list", help="show every expense")
    listing.add_argument("--json", action="store_true")

    summary = commands.add_parser("report", help="show what was spent, per currency")
    summary.add_argument("--month", type=_checked(_month), help="YYYY-MM")
    summary.add_argument("--json", action="store_true")
    return parser


def _add(args, path: str) -> int:
    entry_id = store.add(path, args.date or dates.today(), args.amount, args.currency,
                         args.category, args.note)
    print(f"added {entry_id}")
    return 0


def _list(args, path: str) -> int:
    entries = store.load(path)
    if args.json:
        print(json.dumps({"v": 1, "expenses": entries}, ensure_ascii=False))
        return 0
    for entry in entries:
        note = f" {entry['note']}" if entry["note"] else ""
        print(f"{entry['id']} {entry['date']} {money.show(entry['amount'])} "
              f"{entry['currency']} {entry['category']}{note}")
    return 0


def _report(args, path: str) -> int:
    totals = report.totals(report.in_month(store.load(path), args.month))
    if args.json:
        print(json.dumps({"v": 1, "totals": totals}))
        return 0
    for currency, cents in totals.items():
        print(f"{currency} {money.show(cents)}")
    return 0


COMMANDS = {"add": _add, "list": _list, "report": _report}


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args, os.environ.get("TALLY_FILE", "tally.jsonl"))
    except store.StoreError as exc:
        print(f"tally: {exc}", file=sys.stderr)
        return 1
