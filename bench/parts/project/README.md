# skerry

Keeps the sailings, bookings and money of a small ferry line, from the command line. It needs Python 3.9 or later and nothing else.

## Starting

```
python3 -m skerry sailing add BRN-ULS "2031-05-01 10:00" --seats 40 --deck 30
python3 -m skerry fare set BRN-ULS adult 12.50
python3 -m skerry book S001 --name "Ada Holm" --contact ada@example.test --adults 2
```

The data is kept in `skerry-data` in the current folder. `--data DIR` or `SKERRY_DATA` names another one. `--now "YYYY-MM-DD HH:MM"` or `SKERRY_NOW` acts as if it were
that time. The tests run with `pytest`.

## Commands

`python3 -m skerry [--data DIR] [--now "YYYY-MM-DD HH:MM"] COMMAND`

| Command | Does |
|---|---|
| `sailing add BRN-ULS "2031-05-01 10:00" --seats 10 --deck 30` | adds a sailing; the deck is in metres |
| `sailing list [--on DAY] [--all]` | the sailings to come, with the free seats and deck |
| `sailing delay S001 180` | it leaves that many minutes later |
| `sailing cancel S001` | cancels it and refunds everybody |
| `sailing close S001` | closes it and prints who is aboard |
| `fare set BRN-ULS adult 12.50` | sets a fare: adult, child, infant, bike, car or van |
| `fare list` | the fare table |
| `quote S001 [--adults N] [--children N] [--infants N] [--vehicle KIND:LENGTH]` | what a party would pay |
| `book S001 --name N --contact C [party and vehicle as in quote] [--wait]` | books and takes the money; with `--wait`, puts the party on the waiting list if there is no place |
| `change B0001 S002` | moves a booking to another sailing |
| `cancel B0001` | cancels a booking |
| `show B0001` | one booking |
| `bookings [--sailing S001] [--all]` | the bookings |
| `checkin B0001` | checks a booking in |
| `wait list S001` | the waiting list |
| `wait leave W0001` | takes a party off it |
| `manifest S001` | who is booked on a sailing |
| `report load --from DAY --to DAY` | how full the sailings are |
| `report cash DAY` | the money that moved on a day |
| `export FILE` / `import FILE` | bookings to and from CSV |
| `journal [--last N]` | what was done |

## Rules

**Time.** Every day and time you type or see is line time (UTC+2, the whole year). The files hold UTC.

**Fares.** Fares go in steps of 0.05. A percentage is taken once, of the whole amount and not per person, and rounded to the nearest 0.05, halves up. Sailings advertised for a
Saturday or Sunday cost 10 percent more. A booking keeps the fare it was made at, whatever happens to the fares later. Someone on the waiting list pays the fare of the day they
joined.

**Moving and cancelling.** When a booking moves to another sailing, today's fare of the new sailing holds, and the customer pays or gets back the difference between the two fares.
A customer who cancels gets back, of what they paid: all of it 48 hours or more before the sailing, half of it 24 hours or more before, nothing after that. The hours count to the
advertised time, also when the sailing is late. If we cancel the sailing, everybody gets everything back. Cancelled bookings stay in the file; `bookings` leaves them out unless
you add `--all`.
Only a booking with the status `booked` can be moved or cancelled.

**Places.** Everybody counts as a person, infants too. There are never more people than seats, and never more on the deck than its length. Each vehicle takes its own length plus
0.5 m. A booking needs at least one adult.

**Times of a sailing.** A sailing has an advertised time, which never changes, and the time it leaves, which a delay moves. Bookings and moves are taken until 30 minutes before
the boat leaves. Check-in is open from 3 hours until 20 minutes before it leaves. `sailing list` shows the sailings that have not left yet.

**Waiting list.** The waiting list is strictly in order. When places come free, the first party gets them if all of it fits; if not, nobody does. While anybody waits, every free
place belongs to the list: nobody else gets onto the sailing, however small the party. The first party gets its places in the same command that
frees them.

**Closing.** `sailing close` marks everybody who has not checked in as `no_show`, ends the waiting list and prints who is aboard. After that nothing on that sailing changes.

**Money.** The cash report counts money on the day it moved. Every payment and every refund is an entry of its own in the booking; entries are never altered or removed.

**Lists.** Sailings are listed by the time they leave, manifests by name (ignoring case), everything else by number. In reports `--from` and `--to` are both included and go by the
day the boat leaves. `show` prints everything we keep about a booking.

## Files

`sailings.json`, `bookings.json`, `waitlist.json` and `fares.json` hold the data. Money is in cents, the deck in decimetres.

Every change writes a line to `journal.log`: time, action, number, figures. The file holds numbers and codes only, no names or contacts. A command that is refused changes nothing.
The journal is never shortened.

An import is taken whole or not at all. It needs the columns `sailing`, `name`, `contact` and `adults`; a line without `rates` is booked at today's fare and paid now. An export
read into a folder with the same sailings and no bookings gives the same bookings again.

## Older files

Files from before 2.0 have no `infants` and have `paid` instead of `payments`; they can still be read.
A data folder from an earlier version goes on working as it is.

## Exit codes

0: done. 1: refused by a rule. 2: wrong input. 3: a number or route that isn't there. Errors go to stderr as `skerry: …`.
