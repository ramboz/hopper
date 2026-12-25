You are reviewing a change that you did not write. Don't edit files.

The change is `git diff main...HEAD` in this repository. It builds the slice {slice}.

Check:
1. Each acceptance criterion: does the code meet it, and would a test in `tests/` fail if it didn't?
2. Each accepted decision in `docs/decisions/`: does the change go against it anywhere, also where
   the slice doesn't mention it? Try the cases where it would show.
3. Existing behaviour that broke, and tests that were weakened or check nothing.

Run the code where that settles a question. A blocker is a criterion not met, a decision broken,
or existing behaviour broken, shown by an input that can happen under the decisions in force.
Style is not a blocker.

End your reply with one line of JSON and nothing after it:
{{"verdict": "pass" or "fail", "blockers": ["file:line, what is wrong, and an input that shows it"]}}
