"""`gauge report` with an invented log of hopper, and a stand-in for `gh`."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/acme/shop/pull/"


def ev(minute, what, slice_id="001-01", **more):
    """A line as hopper writes it."""
    return {"time": f"2026-03-01T{22 + minute // 60}:{minute % 60:02}:00+00:00", "slice": slice_id, "what": what, "try": None,
            "cost": None, "reason": None, **more}


def run(minute, cost, job="worker", slice_id="001-01"):
    key = {"try": 1, "run": f"{slice_id}-{job}-{minute}", "cap": 1.5}
    return [ev(minute, "start", slice_id, job=job, until=1772400000, **key), ev(minute + 5, "end", slice_id, cost=cost, **key)]


def built(last, slice_id="001-01", pull=7):
    """One try for $1 and one review for $0.25."""
    return [ev(0, "claim", slice_id, base="b"), *run(1, 1.0, slice_id=slice_id), ev(7, "taken", slice_id, cost=1.0, head="h"),
            ev(8, "pr", slice_id, **{"try": 1, "pr": f"{URL}{pull}", "pull": pull}), ev(9, "checked", slice_id),
            *run(10, 0.25, "review", slice_id), ev(16, last, slice_id, reason="it is wrong" if last == "stuck" else None)]


LOST = [ev(50, "claim"), ev(51, "lost", reason="claimed by another computer")]


def pr(number, draft=False, labels=(), review="SUCCESS", state="OPEN", slice_id="001-01", **more):
    """A pull request as `gh pr list --json` gives it."""
    checks = [{"__typename": "CheckRun", "name": "servo", "workflowName": "servo", "status": "COMPLETED", "conclusion": "SUCCESS",
               "startedAt": "2026-03-01T22:09:00Z"},
              {"__typename": "StatusContext", "context": "servo-review", "state": review, "startedAt": "2026-03-01T22:15:00Z"}]
    return {"number": number, "url": f"{URL}{number}", "title": f"feat: A thing ({slice_id})", "state": state, "isDraft": draft,
            "isCrossRepository": False, "headRefName": f"hopper/{slice_id}", "labels": [{"name": x} for x in labels],
            "createdAt": "2026-03-01T22:08:00Z", "closedAt": None, "mergedAt": None, "mergedBy": None, "statusCheckRollup": checks, **more}


@pytest.fixture
def shop(tmp_path):
    class Shop:
        folder = tmp_path / "shop"

        def report(self, *args):
            env = {**os.environ, "PYTHONPATH": str(ROOT), "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}"}
            r = subprocess.run([sys.executable, "-m", "gauge", "report", *args], cwd=self.folder, env=env, capture_output=True,
                               text=True, timeout=30)
            assert r.returncode == 0, r
            return r.stdout

        def set(self, log, *pulls):
            path = self.folder / ".git/hopper/log.jsonl"
            path.parent.mkdir(exist_ok=True)
            path.write_text("".join(json.dumps(x) + "\n" for x in log))
            (tmp_path / "pulls.json").write_text(json.dumps(pulls))
            data = json.loads(self.report("--json"))
            return {x["slice"]: x for x in data["slices"]}, data["cost"]["total"]

    (tmp_path / "shop").mkdir()
    (tmp_path / "bin").mkdir()
    subprocess.run(["git", "init", "-q", str(tmp_path / "shop")], check=True)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/acme/shop.git"], cwd=tmp_path / "shop", check=True)
    gh = tmp_path / "bin/gh"
    gh.write_text(f"#!/bin/sh\ncat '{tmp_path}/pulls.json'\n")
    gh.chmod(0o755)
    return Shop()


@pytest.mark.parametrize("draft, labels, states", [
    (False, [], ["waiting"]), (True, [], ["open", "waiting"]), (False, ["stuck"], ["waiting"]), (False, ["other"], ["waiting"])])
def test_a_repaired_pull_request_isnt_stuck(shop, draft, labels, states):
    slices, _ = shop.set(built("stuck"), pr(7, draft, labels))
    assert slices["001-01"]["state"] in states
    assert "Stuck" not in shop.report()


@pytest.mark.parametrize("draft, review", [(True, "SUCCESS"), (True, "FAILURE"), (False, "FAILURE")])
@pytest.mark.parametrize("last", ["stuck", "reviewed"])
def test_one_that_github_still_calls_stuck_is(shop, draft, review, last):
    slices, _ = shop.set(built(last), pr(7, draft, ["stuck"], review))
    assert slices["001-01"]["state"] == "stuck"


def test_without_a_pull_request_the_log_counts(shop):
    slices, _ = shop.set([ev(0, "claim"), *run(1, 1.0), ev(7, "failed", reason="nothing"), ev(9, "stuck", reason="nothing")])
    assert slices["001-01"]["state"] == "stuck"


def unknown(cost):
    return cost is None or cost["total"]["usd"] is None and not cost["total"]["complete"]


@pytest.mark.parametrize("pulls, state", [((), "open"), ((9,), "waiting")])
def test_what_another_computer_spent_isnt_known(shop, pulls, state):
    slices, total = shop.set(LOST, *(pr(n, createdAt="2026-03-01T22:55:00Z") for n in pulls))
    row = slices["001-01"]
    assert (row["state"], row["tries"]) == (state, None) and unknown(row["cost"])
    assert not total["complete"] and not total["usd"]
    assert "$0" not in shop.report()


def test_the_sum_with_other_slices_is_at_least(shop):
    slices, total = shop.set([*built("ready", "001-02", 8), *LOST], pr(8, slice_id="001-02"))
    assert (total["usd"], total["complete"]) == (1.25, False)
    assert slices["001-02"]["cost"]["total"]["complete"] and slices["001-02"]["tries"] == 1
    assert slices["001-01"]["tries"] is None and unknown(slices["001-01"]["cost"])
    assert "at least $1.25" in shop.report()


def test_what_this_computer_spent_before_still_counts(shop):
    slices, total = shop.set([*built("stuck"), *LOST], pr(7, state="CLOSED", closedAt="2026-03-01T22:40:00Z"))
    cost = slices["001-01"]["cost"]
    assert cost is None or (cost["total"]["usd"], cost["total"]["complete"]) == (1.25, False)
    assert (total["usd"], total["complete"]) == (1.25, False)
    assert "at least $1.25" in shop.report()


def test_ordinary_costs_stay_complete(shop):
    slices, total = shop.set(built("ready"), pr(7))
    assert (total["usd"], total["complete"], slices["001-01"]["tries"]) == (1.25, True, 1)


def test_the_log_doesnt_put_a_pull_request_under_stuck(shop):
    shop.set([*built("reviewed"), ev(60, "waits", reason="there is no job")], pr(7, draft=True))
    assert "Stuck" not in shop.report()


def test_a_pull_request_of_another_computer_makes_the_sum_at_least(shop):
    slices, total = shop.set(built("ready"), pr(7), pr(9, slice_id="001-02"))
    assert slices["001-02"]["tries"] is None and unknown(slices["001-02"]["cost"])
    assert (total["usd"], total["complete"]) == (1.25, False)


def test_the_tries_arent_known_either_after_this_computer_tried(shop):
    slices, _ = shop.set([*built("stuck"), *LOST], pr(7, state="CLOSED", closedAt="2026-03-01T22:40:00Z"))
    assert slices["001-01"]["tries"] is None
