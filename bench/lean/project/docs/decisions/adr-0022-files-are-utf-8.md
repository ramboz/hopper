---
status: accepted
---

# ADR-0022: Files are UTF-8

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object on its own line in a plain text file. Three commands operate on that file: add appends an expense, list prints the expenses, and report totals them by category. The author works on a Linux laptop, while a second user keeps the same log on a Windows desktop, and the file moves between them by copying and through a shared folder.

Python's built-in open() picks its text encoding from the platform locale when no encoding argument is passed. On most Linux and macOS systems that is UTF-8. On Windows it has historically been a code page such as cp1252 for Western European locales, and other locales map to other code pages. The same bytes can therefore decode to different text depending on where the program runs, or fail to decode at all. This matters for tally because descriptions are free text. An entry such as "café lunch" or "taxi to Zürich, €12" contains characters outside ASCII. A file written on one machine and read on another could show garbled descriptions, or raise UnicodeDecodeError partway through a report.

The failure is quiet, which is why it needs settling now. Garbled text in a listing looks like corruption, and a user may try to repair the file by hand, making things worse. The JSON format itself is defined for exchange as UTF-8, so the data model already points that way. The gap is in the Python code, which needs an explicit encoding at every point where a file is opened. Without a project-wide decision, each new call site is another chance to forget it.

## Decision

Every file is read and written as UTF-8, whatever the machine's locale is.

## Options rejected

**Rely on the platform default.** Leaving open() without an encoding is the smallest change, and it works on the author's Linux laptop. It was rejected because the result depends on the machine. The same command can garble or fail on a Windows desktop, and nothing in the code reveals the problem until someone opens a file another machine wrote. Even on one machine, a Python upgrade or a change to the regional settings could alter the outcome.

**Set the encoding through an environment variable.** Asking users to export PYTHONUTF8=1 before running tally moves the decision out of the code. It only helps when the variable is set, and a user who runs the tool from a scheduled task or an editor integration may never set it. The variable also changes how every other Python program the user runs behaves, which is a side effect tally should not impose.

**Store the file in another encoding.** UTF-16 or Latin-1 could be chosen instead. UTF-16 is a poor fit for line-oriented text: grep, diff and many editors handle it unpredictably, and it roughly doubles the size of mostly ASCII content. Latin-1 cannot represent characters such as the euro sign in a description at all, and it would still disagree with the UTF-8 that most current tools produce.

## Consequences

Behaviour no longer varies between machines. An expense description with an accent, a currency symbol or any other non-ASCII character reads back as it was written, whether the file came from the laptop or the desktop. Because the platform no longer changes the result, bugs reported from one machine should reproduce on another.

The cost is that every open() call must name its encoding. A call that omits the argument falls back to the locale default, and the omission will not show up on the author's own machine, so it is easy to miss in review. A bare open() in a change is a sign this decision has been overlooked. Code that opens files through a helper inherits the same requirement, so the helper is the natural place to keep the argument consistent.

The decision does not address files that already exist and were written under another code page. Those files sit outside its scope, and any handling of them is a separate concern.
