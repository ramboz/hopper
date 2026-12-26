"""The commands."""

import argparse
import os
import sys

from skerry import base, bookings, desk, exchange, fares, reports, sailings, store, waitlist
from skerry.base import show_length, show_money, show_time


def get_party(args):
    return {"adult": args.adults, "child": args.children, "infant": args.infants}


def get_vehicle(args):
    return bookings.parse_vehicle(args.vehicle) if args.vehicle else None


def promoted_lines(pairs):
    return [f"{wid} is now {bid}" for wid, bid in pairs]


def to_pay(cents):
    if not cents:
        return "nothing to pay"
    return f"{show_money(cents)} to pay" if cents > 0 else f"{show_money(-cents)} paid back"


def cmd_sailing_add(data, now, args):
    s = sailings.add(data, now, args.route, base.parse_time(args.departs), args.seats, base.parse_length(args.deck, zero=True))
    return [f"{s['id']} added: {s['route']} {show_time(s['departs'])}"]


def cmd_sailing_list(data, now, args):
    lines = []
    for s in sailings.listing(data, now, args.on and base.parse_day(args.on), args.all):
        seats, deck = bookings.room(data, s)
        line = f"{s['id']}  {show_time(s['departs'])}  {s['route']}  {seats} seats  {show_length(max(deck, 0))} m  {s['status']}"
        if s["departs"] != s["advertised"]:
            line += f"  was {show_time(s['advertised'])}"
        lines.append(line)
    return lines


def cmd_sailing_delay(data, now, args):
    s = sailings.delay(data, now, args.sailing, args.minutes)
    return [f"{s['id']} now leaves {show_time(s['departs'])}"]


def cmd_sailing_cancel(data, now, args):
    count, cents = desk.cancel_sailing(data, now, args.sailing)
    return [f"{args.sailing} cancelled: {count} bookings refunded, {show_money(cents)} paid back"]


def cmd_sailing_close(data, now, args):
    desk.close_sailing(data, now, args.sailing)
    return reports.manifest(data, args.sailing)


def cmd_fare_set(data, now, args):
    cents = base.parse_money(args.amount)
    fares.set_fare(data, now, args.route, args.kind, cents)
    return [f"{args.route} {args.kind} {show_money(cents)}"]


def cmd_fare_list(data, now, args):
    return [f"{route}  {kind}  {show_money(table[kind])}" for route, table in sorted(data["fares"].items())
            for kind in fares.KINDS if kind in table]


def cmd_quote(data, now, args):
    party, vehicle = get_party(args), get_vehicle(args)
    bookings.check_party(party)
    sailing = store.find(data["sailings"], args.sailing, "sailing")
    return [show_money(fares.total(fares.rates_for(data, sailing, vehicle), party))]


def cmd_book(data, now, args):
    what, item = desk.book(data, now, args.sailing, args.name, args.contact, get_party(args), get_vehicle(args), args.wait)
    if what == "waiting":
        return [f"{item['id']} waiting, number {len(waitlist.waiting(data, args.sailing))} on the list"]
    return [f"{item['id']} booked, {to_pay(bookings.paid(item))}"]


def cmd_change(data, now, args):
    difference, promoted = desk.change(data, now, args.booking, args.sailing)
    return [f"{args.booking} moved to {args.sailing}, {to_pay(difference)}", *promoted_lines(promoted)]


def cmd_cancel(data, now, args):
    refund, promoted = desk.cancel(data, now, args.booking)
    return [f"{args.booking} cancelled, {show_money(refund)} paid back", *promoted_lines(promoted)]


def cmd_show(data, now, args):
    b = store.find(data["bookings"], args.booking, "booking")
    s = store.find(data["sailings"], b["sailing"], "sailing")
    fields = [("Sailing", f"{s['id']} {s['route']} {show_time(s['departs'])}"), ("Name", b["name"]), ("Contact", b["contact"]),
              ("People", bookings.show_party(b["party"])), ("Vehicle", bookings.show_vehicle(b["vehicle"])),
              ("Booked", show_time(b["booked_at"])), ("Fare", show_money(fares.total(b["rates"], b["party"]))),
              ("Paid", show_money(bookings.paid(b)))]
    if b["status"] == "booked":
        fields.append(("Refund", show_money(bookings.refund_now(data, b, now))))
    return [f"{b['id']}  {b['status']}", *(f"{name:<10}{value}" for name, value in fields)]


def cmd_bookings(data, now, args):
    if args.sailing:
        store.find(data["sailings"], args.sailing, "sailing")
    return [f"{b['id']}  {b['sailing']}  {b['name']}  {bookings.show_party(b['party'])}  {bookings.show_vehicle(b['vehicle'])}  {b['status']}"
            for b in sorted(data["bookings"], key=lambda b: b["id"])
            if (args.all or b["status"] != "cancelled") and args.sailing in (None, b["sailing"])]


def cmd_checkin(data, now, args):
    desk.checkin(data, now, args.booking)
    return [f"{args.booking} checked in"]


def cmd_wait_list(data, now, args):
    store.find(data["sailings"], args.sailing, "sailing")
    return [f"{n}  {w['id']}  {w['name']}  {bookings.show_party(w['party'])}  {bookings.show_vehicle(w['vehicle'])}  since {show_time(w['joined_at'])}"
            for n, w in enumerate(waitlist.waiting(data, args.sailing), 1)]


def cmd_wait_leave(data, now, args):
    promoted = waitlist.leave(data, now, args.waiting)
    return [f"{args.waiting} taken off the list", *promoted_lines(promoted)]


def cmd_manifest(data, now, args):
    return reports.manifest(data, args.sailing)


def cmd_report_load(data, now, args):
    return reports.load(data, base.parse_day(args.first), base.parse_day(args.last))


def cmd_report_cash(data, now, args):
    return reports.cash(data, base.parse_day(args.day))


def cmd_export(data, now, args):
    return [f"{exchange.write_file(data, args.file)} bookings written"]


def cmd_import(data, now, args):
    return [f"{exchange.read_file(data, now, args.file)} bookings read"]


def cmd_journal(data, now, args):
    lines = store.read_journal(args.data)
    if args.last is not None:
        lines = lines[-args.last:] if args.last > 0 else []
    shown = []
    for line in lines:
        stamp, _, rest = line.partition(" ")
        shown.append(f"{show_time(stamp)} {rest}")
    return shown


def build_parser():
    parser = argparse.ArgumentParser(prog="skerry", description="Sailings, bookings and money of a small ferry line.")
    parser.add_argument("--data", default=os.environ.get("SKERRY_DATA") or "skerry-data", help="the data folder")
    parser.add_argument("--now", help="act as if it were this time: YYYY-MM-DD HH:MM")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(group, name, run, changes=False):
        command = group.add_parser(name)
        command.set_defaults(run=run, changes=changes)
        return command

    def add_group(name):
        return commands.add_parser(name).add_subparsers(dest="what", required=True)

    def add_party(command):
        command.add_argument("--adults", type=int, default=1)
        command.add_argument("--children", type=int, default=0)
        command.add_argument("--infants", type=int, default=0)
        command.add_argument("--vehicle", help="such as car:4.5")

    sailing = add_group("sailing")
    c = add(sailing, "add", cmd_sailing_add, changes=True)
    c.add_argument("route")
    c.add_argument("departs")
    c.add_argument("--seats", type=int, required=True)
    c.add_argument("--deck", default="0")
    c = add(sailing, "list", cmd_sailing_list)
    c.add_argument("--on", metavar="DAY")
    c.add_argument("--all", action="store_true")
    c = add(sailing, "delay", cmd_sailing_delay, changes=True)
    c.add_argument("sailing")
    c.add_argument("minutes", type=int)
    for name, run in (("cancel", cmd_sailing_cancel), ("close", cmd_sailing_close)):
        add(sailing, name, run, changes=True).add_argument("sailing")

    fare = add_group("fare")
    c = add(fare, "set", cmd_fare_set, changes=True)
    c.add_argument("route")
    c.add_argument("kind")
    c.add_argument("amount")
    add(fare, "list", cmd_fare_list)

    c = add(commands, "quote", cmd_quote)
    c.add_argument("sailing")
    add_party(c)
    c = add(commands, "book", cmd_book, changes=True)
    c.add_argument("sailing")
    c.add_argument("--name", required=True)
    c.add_argument("--contact", required=True)
    c.add_argument("--wait", action="store_true")
    add_party(c)
    c = add(commands, "change", cmd_change, changes=True)
    c.add_argument("booking")
    c.add_argument("sailing")
    add(commands, "cancel", cmd_cancel, changes=True).add_argument("booking")
    add(commands, "show", cmd_show).add_argument("booking")
    c = add(commands, "bookings", cmd_bookings)
    c.add_argument("--sailing")
    c.add_argument("--all", action="store_true")
    add(commands, "checkin", cmd_checkin, changes=True).add_argument("booking")

    wait = add_group("wait")
    add(wait, "list", cmd_wait_list).add_argument("sailing")
    add(wait, "leave", cmd_wait_leave, changes=True).add_argument("waiting")

    add(commands, "manifest", cmd_manifest).add_argument("sailing")
    report = add_group("report")
    c = add(report, "load", cmd_report_load)
    c.add_argument("--from", dest="first", metavar="DAY", required=True)
    c.add_argument("--to", dest="last", metavar="DAY", required=True)
    add(report, "cash", cmd_report_cash).add_argument("day")
    add(commands, "export", cmd_export).add_argument("file")
    add(commands, "import", cmd_import, changes=True).add_argument("file")
    add(commands, "journal", cmd_journal).add_argument("--last", type=int, metavar="N")
    return parser


def main(argv=None):
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code
    try:
        data = store.load(args.data)
        lines = args.run(data, base.now(args.now), args)
        if args.changes:
            store.save(args.data, data)
    except base.SkerryError as error:
        print(f"skerry: {error}", file=sys.stderr)
        return error.code
    for line in lines:
        print(line)
    return 0
