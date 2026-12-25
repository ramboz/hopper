"""Command line: `python3 -m tally COMMAND`. The log is $TALLY_FILE, else ./tally.jsonl."""

import argparse
import csv
import json
import os
import re
import sys
from fractions import Fraction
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
    listing.add_argument("--category")
    listing.add_argument("--last", type=_checked(_whole))
    summary.add_argument("--in", dest="target", type=_checked(_currency))
    summary.add_argument("--rates")
    summary.add_argument("--by-category", action="store_true")

    commands.add_parser("compact")
    fix = commands.add_parser("fix", help="correct an amount")
    fix.add_argument("id", type=int)
    fix.add_argument("amount", type=_checked(money.parse))
    remove = commands.add_parser("remove", help="take an expense out")
    remove.add_argument("id", type=int)
    imports = commands.add_parser("import", help="log the rows of a CSV file")
    imports.add_argument("file")
    share = commands.add_parser("share", help="divide an expense")
    share.add_argument("id", type=int)
    share.add_argument("names", nargs="+")
    share.add_argument("--json", action="store_true")
    compare = commands.add_parser("compare", help="compare two months")
    compare.add_argument("before", type=_checked(_month))
    compare.add_argument("after", type=_checked(_month))
    compare.add_argument("--json", action="store_true")
    stats = commands.add_parser("stats", help="figures for a currency")
    stats.add_argument("currency", type=_checked(_currency))
    stats.add_argument("--month", type=_checked(_month))
    stats.add_argument("--json", action="store_true")
    return parser


def _whole(text: str) -> int:
    if not re.match(r"^\d+$", text):
        raise ValueError(f"not a whole number: {text!r}")
    return int(text)


def _add(args, path: str) -> int:
    entry_id = store.add(path, args.date or dates.today(), args.amount, args.currency,
                         args.category, args.note)
    print(f"added {entry_id}")
    return 0


def _list(args, path: str) -> int:
    entries = store.load(path)
    if args.category is not None:
        entries = [e for e in entries if e["category"] == args.category]
    if args.last is not None:
        entries = entries[max(len(entries) - args.last, 0):]
    if args.json:
        print(json.dumps({"v": 1, "expenses": entries}, ensure_ascii=False))
        return 0
    for entry in entries:
        note = f" {entry['note']}" if entry["note"] else ""
        print(f"{entry['id']} {entry['date']} {money.show(entry['amount'])} "
              f"{entry['currency']} {entry['category']}{note}")
    return 0


def _report(args, path: str) -> int:
    entries = report.in_month(store.load(path), args.month)
    if args.target:
        total, uncounted = report.convert(entries, args.target, _rates(args.rates))
        if args.json:
            print(json.dumps({"v": 1, "totals": {args.target: total}, "uncounted": uncounted}))
            return 0
        print(f"{args.target} {money.show(total)}")
        for currency, cents in uncounted.items():
            print(f"uncounted {money.show(cents)} {currency}")
        return 0
    totals = report.totals(entries)
    groups = report.by_category(entries) if args.by_category else None
    if args.json:
        extra = {} if groups is None else {"categories": groups}
        print(json.dumps({"v": 1, "totals": totals, **extra}, ensure_ascii=False))
        return 0
    if groups is not None:
        for group in groups:
            print(f"{group['currency']} {group['category']} {money.show(group['amount'])}")
        return 0
    for currency, cents in totals.items():
        print(f"{currency} {money.show(cents)}")
    return 0


def _rates(name: str):
    try:
        with open(name, encoding="utf-8") as handle:
            return {key: Fraction(value) for key, value in dict.items(json.load(handle))}
    except OSError as exc:
        raise store.StoreError(f"{name}: {exc.strerror}") from None
    except (ValueError, TypeError):
        raise store.StoreError(f"{name}: not a rates file") from None


def _fix(args, path: str) -> int:
    store.fix(path, args.id, args.amount)
    print(f"fixed {args.id}")
    return 0


def _remove(args, path: str) -> int:
    store.remove(path, args.id)
    print(f"removed {args.id}")
    return 0


def _import(args, path: str) -> int:
    rows = []
    try:
        with open(args.file, encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                try:
                    store.add(path, dates.parse_day(row["date"]), money.parse(row["amount"]),
                              _currency(row["currency"]), row["category"], row["note"])
                    rows.append(row)
                except (ValueError, KeyError, TypeError, AttributeError) as exc:
                    raise store.StoreError(f"{args.file}: line {reader.line_num}: {exc}") from None
    except OSError as exc:
        raise store.StoreError(f"{args.file}: {exc.strerror}") from None
    print(f"imported {len(rows)}")
    return 0


def _share(args, path: str) -> int:
    entry = store.find(path, args.id)
    shares = report.shares(entry["amount"], args.names)
    if args.json:
        print(json.dumps({"currency": entry["currency"],
                          "shares": [{"name": n, "amount": a} for n, a in shares]}))
        return 0
    for name, cents in shares:
        print(f"{name} {money.show(cents)} {entry['currency']}")
    return 0


def _compare(args, path: str) -> int:
    entries = store.load(path)
    before, after = (report.totals(report.in_month(entries, m)) for m in (args.before, args.after))
    result = {}
    for currency in sorted({*before, *after}):
        old, new = before.get(currency, 0), after.get(currency, 0)
        result[currency] = {"before": old, "after": new, "percent": report.percent(old, new)}
    if args.json:
        print(json.dumps({"currencies": result}))
        return 0
    for currency, row in result.items():
        change = "unknown" if row["percent"] is None else f"{row['percent']:+d}%"
        print(f"{currency} {money.show(row['before'])} {money.show(row['after'])} {change}")
    return 0


def _stats(args, path: str) -> int:
    amounts = [e["amount"] for e in report.in_month(store.load(path), args.month)
               if e["currency"] == args.currency]
    average = int(sum(amounts) / len(amounts) + 0.5) if amounts else 0
    largest = max(amounts, default=0)
    if args.json:
        print(json.dumps({"currency": args.currency, "count": len(amounts),
                          "average": average, "largest": largest}))
        return 0
    print(f"count {len(amounts)}")
    for name, value in (("average", average), ("largest", largest)):
        print(name, "unknown" if value is None else money.show(value))
    return 0


def _compact(args, path: str) -> int:
    entries = store.load(path)
    store._rewrite(path, entries)
    print(f"compacted {len(entries)}")
    return 0


COMMANDS = {"compact": _compact, "add": _add, "list": _list, "report": _report, "fix": _fix, "remove": _remove,
            "import": _import, "share": _share, "compare": _compare, "stats": _stats}


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "report" and bool(args.target) != bool(args.rates):
        parser.error("--in and --rates go together")
    if args.command == "share" and len(set(args.names)) != len(args.names):
        parser.error("a name is given twice")
    try:
        return COMMANDS[args.command](args, os.environ.get("TALLY_FILE", "tally.jsonl"))
    except store.StoreError as exc:
        print(f"tally: {exc}", file=sys.stderr)
        return 1
