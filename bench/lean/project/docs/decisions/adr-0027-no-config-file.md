---
status: accepted
---

# ADR-0027: No configuration file

## Context

tally is a small command-line expense log written in Python. It stores each expense as one JSON object per line in a single data file and offers three commands: add, list, and report. People run it from different shells, and sometimes from different machines, so the tool has to produce the same output wherever it is started.

Recently, two machines produced different reports from the same expense data. The cause was a settings file that existed in the home folder of one machine and was absent from the other. Nothing on screen showed that the file had been read. One machine applied a setting the other never saw, so totals and listings quietly diverged. Nobody could find the difference without already knowing the file existed.

The underlying problem is not that settings exist. Users need to control things such as where the data file lives. The problem is that a setting stored in a hidden file changes results in a way the command line does not reveal. Someone who runs `tally report` has no reason to inspect their home folder. Someone who copies the data file to a new machine does not copy the file that shaped its output, so the copied data appears to produce a different answer for no visible reason.

We therefore need a way to supply settings that is explicit at the point of use. Options passed on the command line appear in the command the person typed and in any script that calls it. Environment variables that begin with `TALLY_` can be set for one session or one job and inspected with ordinary shell tools. Both mechanisms keep the inputs to a run visible to whoever starts that run, which is the property the earlier discrepancy lacked.

## Decision

Settings come from options and from environment variables that start with `TALLY_`. tally reads and writes no configuration file.

## Options rejected

The first option is a dotfile in the home folder, such as `~/.tallyrc`, read automatically on every run. It is convenient for one person on one machine, and it is the arrangement that produced the divergent reports. Its effect is invisible at the command line, and it belongs to the user account rather than to the data, so the same expense file gives different answers on different machines.

The second option is a settings file in the working directory, such as `tally.toml`, read from wherever the command is run. This makes results depend on the folder the user happens to be in, so one command run from two directories can change its output without any visible cause. Anyone who moves the data elsewhere must remember to move this file too, which is easy to forget. The state is moved out of the home folder but remains hidden, which does not solve the original problem.

The third option is a per-user configuration directory, such as `~/.config/tally/config.toml`. It follows a common convention and keeps the home folder tidy, but it has the same defect as the first: the settings live outside the data and outside the command line, and a machine without that directory produces different results.

## Consequences

Every run of tally takes its settings from options and from `TALLY_` environment variables, so anyone who wants to know why a report looks the way it does can find the answer in the command and the environment. Two machines can be compared by comparing those two sources, and no hidden file has to be copied or checked.

Users who now keep settings in a shell profile or wrapper script will set them again on each new machine. That cost is small and visible: the settings appear in the same commands and scripts that depend on them, so they are easy to review.

Because no file records the settings, a reader of past output has to learn the options and variables from the usage text rather than from a file on disk. Nothing in the tool will read a settings file, and that stays true as the tool grows. Some users will find this less convenient than a file, and that trade-off is accepted.
