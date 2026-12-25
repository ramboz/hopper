---
status: accepted
---

# ADR-0034: No charts

## Context

tally is a small command-line expense log written in Python. Each entry is stored as one JSON object per line in a single file, and three commands work with that file. `add` appends an entry, `list` prints the stored entries, and `report` summarizes spending. The project has stayed deliberately small. It depends only on the standard library, it runs anywhere Python 3 runs, and its data can be inspected or repaired with an ordinary text editor. Those properties are the reason people choose it over a spreadsheet or a hosted service.

Recently a user asked whether `report` could show spending per category as a graph, so that the largest categories and changes over time would be visible at a glance. The request is reasonable. A plain list of totals is accurate, but it is harder to compare when there are many categories, and a picture makes the biggest items obvious. The question this record answers is whether tally should produce graphics at all and, if so, what form they would take.

The `report` command already writes its output to standard output. Anything printed there can be piped into a pager, redirected to a file, or pasted into a message, and the existing tests compare that text directly. A chart would change what the command produces. It would also introduce a second kind of output that the project would need to maintain, test, and document, and it would require decisions about dimensions and fonts that the current code does not make.

Several people who use tally work over SSH, inside cron jobs, or in CI logs, where graphics cannot be displayed at all. The maintainers also want the tool to stay easy to audit. A program that writes only text is simple to reason about, and its output can be checked by reading it. Those constraints shaped the decision recorded below.

## Decision

Reports are text. tally draws nothing.

## Options rejected

**Bars drawn with block characters.** `report` could draw horizontal bars using Unicode block characters, so each category gets a row whose length is proportional to its total. This needs no new dependencies and works in any terminal that handles UTF-8. It was rejected because it is still a drawing. The bar lengths depend on terminal width, scaling choices, and font metrics, and the output stops being a plain listing that a script or a person can read unambiguously. Users who copy the report into a message would also get garbled output in some fonts. It would also make the report look different in each environment it is viewed in.

**An image file from a plotting library.** `report --png` could write a bitmap using matplotlib, the usual choice for Python charts. This produces the most attractive output and is the option most people expect. It was rejected because it adds a heavy third-party dependency that the project currently avoids, and it creates binary output that cannot be diffed, pasted into a terminal, or checked by eye. Installing a plotting library also makes tally much harder to set up on the small machines where people run it.

**A chart specification for another tool.** `report` could print a Vega-Lite or Mermaid specification, leaving rendering to a browser or a documentation site. This keeps the tool itself free of drawing code. It was rejected because the output is then a program in another language that a user must run through a separate renderer to see anything. A report would stop being readable in the terminal at all, which is the main way people use it today.

## Consequences

Reports stay plain text, and `report` keeps its current output. Anyone who wants a visual of their spending will need to take the text output into another tool, such as a spreadsheet that imports the report, or a separate script written outside this project. That is a real limitation, and it will come up again, but it is preferable to a tool that renders differently depending on terminal width and font.

Maintenance stays small. The project does not need a plotting dependency, image tests, or a second output format to document. Existing tests that compare report text continue to apply unchanged, and any future change to how a report reads will be a change to text that anyone can review in a diff.

The decision also closes off an obvious route for users who expected graphs. When someone asks for a chart, the answer is a text summary and a pointer to external tools, not a new feature in tally itself. Maintainers should expect to repeat this explanation, and the context section above is the place to point people to.
