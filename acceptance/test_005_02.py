"""Slice 005-02: the branch of a slice that was merged goes."""

import json
import time

import pytest
from stand_ins import ROOT, a_slice, git

BRANCH = "hopper/001-01"


def merge(world, number=1, **more):
    """As a person does it on GitHub, which leaves the branch."""
    data = world.github
    pull = data["pulls"][number - 1]
    tree = git("merge-tree", "--write-tree", "main", pull["head"], cwd=world.bare)
    git("update-ref", "refs/heads/main", git("commit-tree", "-p", "main", "-m", "merged", tree, cwd=world.bare), cwd=world.bare)
    pull.update({"state": "closed", "merged": True, **more})
    (world.bin / "github.json").write_text(json.dumps(data))


def move(world):
    commit = git("commit-tree", "-p", BRANCH, "-m", "mine", f"{BRANCH}^{{tree}}", cwd=world.bare)
    git("update-ref", f"refs/heads/{BRANCH}", commit, cwd=world.bare)


def plan(world, files):
    """On top of what was merged."""
    git("fetch", "-q", "origin", cwd=world.seed)
    git("reset", "-q", "--hard", "origin/main", cwd=world.seed)
    world.plan(files)


def rows(world):
    return json.loads(world.run("status", "--json"))["slices"]


@pytest.fixture
def built(ready):
    """One slice waits for the owner."""
    ready.run()
    assert ready.claims == [BRANCH] and ready.events("ready")
    return ready


# 1. A person has merged it.
def test_after_a_person_has_merged(built):
    merge(built)
    main, before = built.tip(), rows(built)
    out = built.run()
    assert not built.claims and BRANCH in out
    assert built.tip() == main and rows(built) == before and before[0]["state"] == "merged"
    assert len(built.lines()) == 1 and "nothing to start" in out
    assert BRANCH not in built.run()
    assert len(built.events("merged")) == 1


def test_it_goes_on_with_the_next_slice(built):
    merge(built)
    plan(built, {"001-02": a_slice(needs="001-01")})
    built.run("run", "--all")
    assert built.claims == ["hopper/001-02"] and len(built.lines()) == 2


# 2. hopper was killed.
def test_after_hopper_was_killed_right_after_the_merge(ready):
    ready.setting(merge="auto")
    ready.gh("if merge: kill[:] = [str(len(data['calls'])), 'after']")
    ready.start("run").communicate(timeout=60)
    assert ready.claims == [BRANCH] and ready.github["pulls"][0]["merged"]
    ready.gh("")
    ready.run()
    ready.run()
    assert not ready.claims and len(ready.lines()) == 1 and len(ready.events("merged")) == 1


# 3. What stays.
def test_a_branch_of_another_computer_stays(ready):
    ready.plan({"001-01": a_slice("done")})
    git("update-ref", f"refs/heads/{BRANCH}", "main", cwd=ready.bare)
    ready.run()
    assert ready.claims == [BRANCH]


def test_a_branch_that_somebody_has_pushed_to_stays(built):
    merge(built)
    move(built)
    built.run()
    assert built.claims == [BRANCH]


def test_a_branch_that_moves_in_that_moment_stays(built):
    merge(built)
    built.gh(f"""
if path.endswith("/pulls/1") and not (here / "moved").exists():
    (here / "moved").touch()
    git("update-ref", "refs/heads/{BRANCH}", git("commit-tree", "-p", "{BRANCH}", "-m", "mine", "{BRANCH}^{{tree}}"))
""")
    built.run()
    assert (built.bin / "moved").exists() and built.claims == [BRANCH]


@pytest.mark.parametrize("state,merged", [("open", False), ("closed", False)])
def test_work_that_was_not_merged_stays(built, state, merged):
    """The slice is done on main all the same: somebody built it another way."""
    merge(built, state=state, merged=merged)
    built.run()
    assert built.claims == [BRANCH]


def test_a_slice_that_is_not_done_keeps_its_branch(built):
    merge(built)
    git("update-ref", "refs/heads/main", "main^", cwd=built.bare)
    built.run()
    assert built.claims == [BRANCH]


def test_a_slice_that_another_hopper_here_works_on_keeps_its_branch(ready):
    ready.servo("""
import time
if "review" in given:
    (here / "asked").touch()
    while not (here / "go").exists(): time.sleep(0.05)
""")
    first = ready.start("run")
    while not (ready.bin / "asked").exists():
        time.sleep(0.05)
        assert first.poll() is None, first.communicate()
    merge(ready)
    ready.run()
    claims = ready.claims
    (ready.bin / "go").touch()
    first.communicate(timeout=60)
    assert claims == [BRANCH]
    ready.run()
    assert not ready.claims


# 4. Trouble with it.
@pytest.mark.parametrize("trouble", ["GitHub", "a rule"])
def test_trouble_with_it_does_not_end_the_run(built, trouble):
    merge(built)
    plan(built, {"001-02": a_slice()})
    if trouble == "GitHub":
        built.gh("if path.endswith('/pulls/1'): refuse('HTTP 502')")
    else:
        git("config", "receive.denyDeletes", "true", cwd=built.bare)
    out = built.run()
    assert built.claims == [BRANCH, "hopper/001-02"] and "001-02: waiting for the owner" in out
    built.gh("")
    git("config", "receive.denyDeletes", "false", cwd=built.bare)
    built.run()
    assert built.claims == ["hopper/001-02"]


# 5. The status changes nothing.
def test_the_status_deletes_nothing(built):
    merge(built)
    for args in (["status"], ["status", "--json"]):
        built.run(*args)
    assert built.claims == [BRANCH]


# 6. It stays small.
def test_the_size():
    lines = [x for path in (ROOT / "hopper").rglob("*.py") for x in path.read_text().splitlines() if x.strip()]
    assert len(lines) <= 1050
