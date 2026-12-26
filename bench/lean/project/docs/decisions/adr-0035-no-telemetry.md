---
status: accepted
---

# ADR-0035: No telemetry

## Context

tally is a small command-line expense log written in Python. Each expense is stored as one JSON object per line in a plain text file, and the three commands, add, list, and report, read and write that file directly. The tool is meant for one person tracking personal spending on their own machine. It has no server component, no account system, and no requirement to reach the network to do its work.

The question of telemetry came up while planning the first release. Usage data is a common addition to command-line tools: install counts, command frequencies, error reports, and timing figures can help maintainers decide where to spend effort. Collecting them would have been easy, and several comparable projects do so by default or behind an opt-in flag. However, tally's users are recording their money, and the contents of an expense log are sensitive even when each entry looks mundane. Any mechanism that sends data off the machine, even data that appears anonymous, gives that information a route out of the user's control, and it commits the project to a promise it must keep for as long as the tool exists.

The project is also small enough that its maintainers can learn what matters from direct feedback, issue reports, and their own use. Against that, the value of telemetry is modest and its cost in trust and complexity is high. This record therefore fixes the decision that tally records nothing about how it is used, and the rest of the design should be read in that light.

## Decision

tally records nothing about how it is used.

## Options rejected

**Opt-in telemetry.** The project could ship telemetry that stays off unless the user sets a flag or environment variable. This keeps the default behavior clean, but the code would still have to be written, maintained, and tested, and it would still create a channel that a later change might widen. Users who enable it are usually the most engaged and least representative, so the data would mislead more than it informed. The project would also have to explain to every user exactly what the flag collects. Rejected, because the flag itself becomes a permanent surface.

**Default anonymous counters.** Sending command names and timing values with a random installation identifier was considered. Even without expense content, the identifier links sessions together over time, and a network request from a tool that otherwise never touches the network changes what users expect when they run it. Anonymity is also hard to keep once an identifier and a timestamp travel together. Rejected.

**Local usage log.** tally could record its own usage in a separate file the user can inspect. This avoids network traffic entirely, but it still writes records about how the tool is used, which is the thing this decision rules out. It also adds a second file to explain, back up, and keep in step with the first, and users would have to decide whether to trust a file the program keeps about them. Rejected.

## Consequences

The most direct consequence is that the maintainers learn about tally only through what users choose to tell them. Bug reports, feature requests, and direct conversation will carry all the information the project has about how the tool is used, and that information will be uneven and incomplete. Some features may be used heavily and never reported, while others may be dropped because nobody mentioned them. This is an acceptable cost for a small tool whose audience is individuals, but it means prioritization is a judgment call rather than a measurement.

The decision also keeps the program's behavior easy to state. A user can read the source and confirm that nothing leaves the machine and that nothing about their session is stored beyond the expense file itself. Documentation can say this plainly and without qualification.

Anyone who wants usage figures for their own purposes will need to gather them outside tally, for example by wrapping the command in their own tooling. That work belongs to them, not to the project.
