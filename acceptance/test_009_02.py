"""Slice 009-02: a project that is set up now gets the new names of servo's two results."""

import json
import re
from pathlib import Path

SETUP = Path(__file__).resolve().parents[1] / "skills/setup"
JOB, STATUS = "servo-tests-and-rules", "servo-code-review"


def step(number):
    """The text of one step of the skill, on one line."""
    text = (SETUP / "SKILL.md").read_text().split(f"\n## {number}. ")[1].split("\n## ")[0]
    return " ".join(text.split())


def workflow():
    return (SETUP / "servo.yml").read_text()


# 1.
def test_the_jobs_of_the_workflow():
    jobs = workflow().split("\njobs:\n")[1]
    assert re.findall(r"^  ([\w-]+):", jobs, re.M) == [JOB, "unclaimed"]
    assert "\n    name:" not in jobs.split("  unclaimed:")[0]  # GitHub would show that in place of the job's own name
    assert not re.search(r"name: *['\"]?(servo-code-review|servo-review)['\"]? *$", jobs, re.M)


def test_the_rest_of_the_workflow_stays():
    first, second = workflow().split("\njobs:\n")[1].split("  unclaimed:")
    assert "types: [opened, synchronize, reopened, edited]" in workflow() and "\npermissions: {}\n" in workflow()
    assert "contents: read" in first and "write" not in first and "statuses: write" in second


# 2.
def test_both_lines_name_one_release_that_knows_the_new_names():
    calls = re.findall(r"uses: ramboz/servo/(check\S*)@([0-9a-f]{40})\b(?: +# v(\S+))?", workflow())
    assert [call[0] for call in calls] == ["check", "check/unclaimed"] and calls[0][1] == calls[1][1]
    assert re.match(r"[1-9]\d*\.\d+\.\d+", calls[0][2]), calls[0][2]
    too_old = r"1\.0\.0-(beta\.[0-6]|rc\.1)"  # rc.1 came before the betas, whatever its name says
    assert not re.fullmatch(too_old, calls[0][2])
    if calls[0][2] == "1.0.0-beta.7":
        assert calls[0][1] == "10452e8539542b078ca74b0e7f67ec53305d1465"


# 3.
def test_the_branch_rules_ask_for_both():
    rules = json.loads((SETUP / "ruleset.json").read_text())
    checks = next(r["parameters"] for r in rules["rules"] if r["type"] == "required_status_checks")
    assert [c["context"] for c in checks["required_status_checks"]] == [JOB, STATUS]
    assert [c.get("integration_id") for c in checks["required_status_checks"]] == [15368, None]
    assert checks["strict_required_status_checks_policy"] and rules["bypass_actors"] == []


# 4.
def test_the_pull_request_and_the_trial_name_them():
    text = step(4)
    assert f"`{JOB}`" in text and f"`{STATUS}`" in text and "not reviewed" in text
    assert "Its check `servo` fails" not in text and "`servo` has to pass" not in text


def test_the_question_about_the_rules_names_them():
    assert re.search(f"`{JOB}` and `{STATUS}` are green", step(5))


# 5.
def test_an_older_servo_or_hopper_is_found_out_first():
    text = step(1)
    assert "`servo --version`" in text and "1.0.0-beta.7" in text and "1.0.0-rc.1" in text
    assert "`hopper --version`" in text and "0.2.0-beta.2" in text


# 6.
def test_a_project_with_the_old_names_gets_rules_with_the_old_names():
    for text in (step(4), step(5)):
        assert "the job `servo`" in text and "`servo-review`" in text
    assert "copy of `ruleset.json`" in step(5)


# 7.
def test_the_skill_hopper_names_the_check():
    text = " ".join((SETUP.parent / "hopper/SKILL.md").read_text().split())
    assert f"the check `{JOB}`" in text and re.search(f"`{JOB}`[^.]*`servo`", text)
