"""Slice 007-07: the title of a pull request passes the usual check for titles, whatever its slice's heading begins with."""

import re

import pytest
from stand_ins import a_slice

USUAL = re.compile(r"(feat|fix)\([a-z0-9-]+\)!?: [a-z].*[^.]")  # as .github/workflows/pr-title.yml has it


@pytest.mark.parametrize("heading,title", [
    ("`gauge report` names it", "feat(x): slice: `gauge report` names it"), ('"Total" is a number', 'feat(x): slice: "Total" is a number'),
    ("JSON as output", "feat(x): slice: JSON as output"), ("GitHub is asked once", "feat(x): slice: GitHub is asked once"),
    ("3 new commands", "feat(x): slice: 3 new commands"), ("--json has it", "feat(x): slice: --json has it"), ("Über uns", "feat(x): slice: über uns"),
    ("Fix `hopper status` saying too much", "fix(x): slice: `hopper status` saying too much"), ("Fix JSON as output", "fix(x): slice: JSON as output"),
    ("A total", "feat(x): a total"), ("Read JSON", "feat(x): read JSON"), ("Fix the total", "fix(x): the total"), ("add `--json`.", "feat(x): add `--json`.")])
def test_the_title(ready, heading, title):
    ready.plan({"001-01": a_slice(title=heading)})
    ready.run()
    pull, = ready.github["pulls"]
    assert pull["title"] == f"{title} (001-01)" and USUAL.fullmatch(pull["title"])


def test_a_long_one_still_fits(ready):
    ready.plan({"001-01": a_slice(title="`Total` " + "many words " * 40)})
    ready.run()
    title = ready.github["pulls"][0]["title"]
    assert len(title) <= 256 and title.startswith("feat(x): slice: `Total` many words") and title.endswith("… (001-01)") and USUAL.fullmatch(title)
