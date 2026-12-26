---
status: accepted
---

# ADR-0041: Notes are never parsed

## Context

tally keeps a personal expense log. Each expense is appended as one line in a plain file, and three commands work on that file: add records a new expense, list prints the entries, and report summarises spending. Every expense carries a free-text note, which the user types when recording a purchase, such as "lunch with Sam" or "train to Lyon, return ticket reimbursed". The note is the only place where the user can say anything about an expense beyond its amount and date.

Early in the design, the question came up of what the note should mean to the program. Users write notes quickly and inconsistently. Some write a place, some write a reason, and some write a shorthand that only makes sense to them a month later. It is tempting to give the note a small grammar, for example hashtags that group expenses or a key-value form that the report could total by. Such a grammar would turn a note from something a person reads into something the program has to interpret, and every interpretation rule becomes a case the program must handle and the user must learn.

The file is plain text, so a user can open it in any editor and see what they wrote. A parsed note would look like ordinary text there but behave like a directive in the tool, which is a surprising split. The command-line interface is also deliberately small, and a note syntax would need its own help text, its own errors, and its own tests before any of it provided value.

The decision below settles this question.

## Decision

A note is free text. tally shows it and reads no meaning from it.

## Options rejected

Hashtags such as #food or #travel inside the note would let report group spending without a separate field. The appeal is that nothing new has to be typed. The cost is that tally must now decide what counts as a tag, where one may appear, and what happens to ordinary text that merely looks like one, such as a note mentioning a channel name. Each edge case becomes a rule that report depends on, so a note could change meaning after a change to the parser.

A key-value form such as category=travel inside the note has the same problem with more syntax. It raises quoting questions, since values may contain spaces, and it invites several pairs per note, which then need an order and a rule for repeated keys. It also turns the note into a small language, so help text, error messages, and tests must grow to cover it.

Parse notes only when report runs, leaving add and list untouched. This keeps the stored text unchanged but still makes the report depend on how notes are read. It moves the problem rather than removing it, because the report would still depend on note text that the user cannot see from the command line.

## Consequences

Users can write any text in a note, and tally will store it and show it exactly as entered. The report does not group, total, or filter by note, and no command accepts note text as an instruction. Anyone who wants to group expenses by reason must do it outside tally, for example by searching the output of list or by exporting the file to a spreadsheet and sorting there.

The decision has a cost in reporting. Spending cannot be broken down by a theme the user wrote into notes, so a user who wants that breakdown will find the note field too weak for it. Such users will have to accept that limit or keep their own record alongside tally.

On the positive side, the behaviour is easy to predict. A note written today will display the same way in every later version, and changing how the report works cannot change what a note means. Tests for note handling reduce to checking that text round-trips unchanged, which is a small surface to maintain. Future contributors who want structured tags will need a new decision, because this one closes that path for notes.
