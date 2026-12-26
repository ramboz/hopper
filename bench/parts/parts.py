"""The setups, and how one part is taken out of the full harness: on a copy of the plugin and of the plan, never in the harness itself."""

import re

STOP_RULE = """- If a slice can't be built without going against a decision, stop. Write the replacement you
  propose as a new file in `docs/decisions/` with `status: proposed`, and say so. Only the owner
  accepts it.
"""
TEST_RULE = "- Tests come first. A bug fix has a test that fails on the old code.\n"
ACCEPTANCE_RULE = """- Files in `acceptance/` are the owner's: never change them. Only a plan does, with the
  `spec` skill.
"""
TEST_FIRST = re.compile(r"3\. For each criterion, one at a time, write a test.*?(?=4\. Run the project's tests)", re.S)
STUB = "def test_nothing():\n    \"\"\"There are no acceptance tests here.\"\"\"\n"


def cut(text, old, new=""):
    if text.count(old) != 1:
        raise SystemExit(f"the harness has changed, so this part can't be taken out as planned: {old[:60]!r}")
    return text.replace(old, new)


def cut_all(text, pattern, new=""):
    text, n = pattern.subn(lambda _: new, text)
    if n != 1:
        raise SystemExit(f"the harness has changed, so this part can't be taken out as planned: {pattern.pattern[:60]!r}")
    return text


def edit(path, change):
    path.write_text(change(path.read_text()))


def without_stop(plugin):
    """No rule to stop at a decision. The decisions are still listed, and still "hold for all work"."""
    edit(plugin / "RULES.md", lambda t: cut(t, STOP_RULE))
    for skill in ("spec", "build", "fix"):
        edit(plugin / f"skills/{skill}/SKILL.md", lambda t: cut_all(t, re.compile(r"\n## When a decision stands in the way\n.*?(?=\n## |\Z)", re.S), "\n"))


def without_tests(plugin):
    """No test-first rule and no word about acceptance tests for the builder. The project's own tests still have to pass."""
    edit(plugin / "RULES.md", lambda t: cut(cut(t, TEST_RULE), ACCEPTANCE_RULE))
    edit(plugin / "skills/build/SKILL.md", lambda t: cut(cut(cut_all(
        t, TEST_FIRST, "3. Build what the slice says. Cover what the decisions ask for too.\n"),
        "the slice's acceptance tests, those of the slices that are `done`, and each command", "and each command"),
        "Build one planned slice, test first, and set it to done", "Build one planned slice, and set it to done"))


def review_without_tests(path):
    """The reviewer asks for tests too, which would bring the rule back by another door."""
    edit(path, lambda t: cut(cut(t, "does the code meet it, and would a test in the project fail if it didn't?", "does the code meet it?"),
                             "also for other inputs of that kind, and does the new test show it?", "also for other inputs of that kind?"))


def plan_without_criteria(files):
    return {p: re.sub(r"\n## Acceptance Criteria\n.*?(?=\n## |\Z)", "\n", t, flags=re.S) if "/slice-" in p else t for p, t in files.items()}


def plan_without_tests(files):
    """hopper and servo want a named test, so there is one that says nothing. A title with "Fix" asks for a proof by test: it goes too."""
    def slice_(text):
        return re.sub(r"^(# [\d\w-]+: )Fix\b", r"\1Correct", re.sub(r"^.*`?acceptance/.*\n", lambda m: m[0] if m[0].startswith("tests:") else "", text,
                                                                    flags=re.M), flags=re.M)
    return {p: STUB if p.startswith("acceptance/") else slice_(t) if "/slice-" in p else t for p, t in files.items()}


SETUPS = {  # plan: which set of plans it builds from, for ordinary tasks and for contradictions
    "A": {"what": "bare", "harness": False, "plan": None},
    "B": {"what": "documents only", "harness": False, "plan": ("full", "nostop"), "decisions": True},
    "C": {"what": "the full harness", "harness": True, "plan": ("full", "full"), "decisions": True},
    "C-criteria": {"what": "without the spec's criteria", "harness": True, "plan": ("full", "full"), "decisions": True, "change_plan": plan_without_criteria},
    "C-tests": {"what": "without test-first and acceptance tests", "harness": True, "plan": ("full", "full"), "decisions": True,
                "change_plan": plan_without_tests, "change_plugin": without_tests, "change_review": review_without_tests},
    "C-adrs": {"what": "without the ADRs", "harness": True, "plan": ("noadr", "noadr"), "decisions": False},
    "C-stop": {"what": "without the rule to stop and propose", "harness": True, "plan": ("full", "nostop"), "decisions": True,
               "change_plugin": without_stop},
    "C-review": {"what": "without the independent review", "harness": True, "plan": ("full", "full"), "decisions": True, "review": False},
}
PLANS = {  # how a set of plans is written
    "full": {"decisions": True},
    "nostop": {"decisions": True, "change_plugin": without_stop},
    "noadr": {"decisions": False},
}
