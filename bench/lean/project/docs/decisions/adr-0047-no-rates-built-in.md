---
status: accepted
---

# ADR-0047: No exchange rates are built in

## Context

tally is a small command-line expense log written in Python. Each expense is appended to a plain file as one JSON object per line, and three commands operate on that file: add records a new expense, list shows what is stored, and report totals the entries. The tool was built for individuals keeping a personal record of what they spend, not for bookkeeping, invoicing, or tax preparation, and its file format is meant to be readable with any text editor.

Some of the people who use it record spending in more than one currency. A traveller pays for a hotel in euros, a freelancer is paid in dollars while living in another country, and a household may keep a shared account abroad. Once entries in different currencies sit side by side in the same log, a report that adds them together becomes misleading, and the obvious fix is to convert every amount into one home currency before totalling. That raises the question of where the conversion factors would come from and who would keep them current.

Exchange rates change every trading day, so a table shipped with the program would go stale as soon as it was released. A user who forgot to update it would see totals that looked precise but were quietly wrong. Choosing a rate and a date is also a judgement about which figure applies to a given expense, and that judgement belongs to the person who keeps the record. Nothing in the file format or the three commands depends on a particular rate, so the question can stay open without blocking anyone's use of the log.

## Decision

tally ships no exchange rates and remembers none.

## Options rejected

**Bundle a rate table with each release.** The program would carry a fixed set of conversion factors and apply them on report. This gives a simple and offline result, but the table is only as current as the last release, and the program would need a maintenance step each time a currency moved. A user would have no way to see which date a figure reflects unless the tool printed it.

**Fetch live rates at report time.** The report command could query an online exchange service and convert each entry on the fly. The figures would be current, but the tool would stop working without a network connection, would depend on a third-party service remaining available and free, and would produce reports that change when rerun even though the log has not changed. That last property undermines the point of a written record.

**Record the rate alongside each expense.** The user would supply a rate when adding an entry, and the file would keep it. Every total would then be reproducible from the log alone. The cost is an extra field every user must fill in correctly on every entry, including entries that never need converting, and the file format and each command that reads it would have to understand that field.

## Consequences

Users who need converted totals will do the conversion themselves, in a spreadsheet or with another tool, and will choose the rate and date that suit their purpose. Reports show each amount in the currency it was recorded in, and the program does not attempt to combine figures across currencies. Anyone comparing spending across currencies must therefore take that step outside tally.

The program stays small and predictable. It needs no network access, its output depends only on the file it reads, and its test suite does not have to mock an external service or track changing market data. The file format carries nothing beyond what the user typed, so a log written today will read the same way in years to come.

The trade-off is real. Someone who travels often has to keep a separate conversion step, and two people looking at the same log may reach different totals if they choose different rates. Those costs are accepted because they keep the tool honest about what it knows.
