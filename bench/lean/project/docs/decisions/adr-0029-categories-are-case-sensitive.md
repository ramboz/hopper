---
status: superseded
superseded_by: ADR-0049
---

# ADR-0029: Categories are case-sensitive

## Context

In its first version, `tally` treated categories as case-insensitive. When an entry was added, its category was matched against existing categories while ignoring letter case, so `food` entered later was filed under whichever spelling had appeared first. The reasoning was that people type quickly, rarely care about capitalization, and the tool should absorb that variation on their behalf. In practice the behaviour produced surprises. A report could show a single row labelled `Food` for entries that the user remembered entering as `food`, and the displayed spelling depended on which entry happened to come first in the file. Nothing recorded that a folded match had taken place, so the discrepancy could not be explained from the data alone. Totals were also misleading when entries from different sources followed different habits, because they merged without any sign that they had.

The problem surfaced while checking a month of report output against the source file. The tool was reading the same string as two different things depending on history, which makes totals hard to trust. The earlier behaviour was judged wrong and has been replaced.

The replacement treats each category as the exact string the user typed. `Food` and `food` are separate categories, and a report lists each one on its own line. Comparison is exact, and people are expected to type a category the same way each time. Any total can therefore be traced back to the entries that produced it.

## Decision

`Food` and `food` are two categories. Comparison is exact, and people are expected to type them the same way.

## Options rejected

**Case-insensitive matching.** This was the original behaviour. It is convenient at entry time, but it makes the meaning of a stored category depend on the order of earlier entries, and the report cannot show that dependency. It was rejected for that reason.

**Lowercasing on write.** Each category could be stored in lowercase, so that all spellings collapse at the moment of entry. This still changes what the user typed without telling them, and reports would show a spelling the user never entered. It also hides the same ambiguity that case-insensitive matching has, only one step earlier.

**A fixed list of canonical categories.** The tool could require each category to appear on a configured list and reject anything else. This gives consistent spelling, but it asks for setup before the first entry and turns every new category into a configuration change. A small tool for personal expense logging should not need that, so the option was rejected.

## Consequences

Users must type categories consistently, and the tool will not correct them. A typo such as `Foood`, or a stray space, creates a new category that appears as its own line in every report. Reports will show whatever spellings are present in the file, so a category split across spellings will appear as several lines rather than one total. Anyone who wants a combined figure has to correct the spelling in the file or add the lines together by hand.

This is a deliberate trade. Totals stay traceable to what was entered, and the tool's behaviour no longer depends on the order of earlier entries. Tests should assert that `Food` and `food` are distinct categories, so that the behaviour cannot drift back to case-insensitive matching without a visible change in the test results.
