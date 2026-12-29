"""Slice 006-02: a pull request that is behind main is brought up to date."""

import json
import re
import shutil

import pytest
from conftest import REVIEW, SERVO, a_slice, git
from test_all import ends, reviews
from test_finish import CALLS, merges

# As GitHub does with a branch rule that takes only what is up to date.
STRICT = """
def lacks(pull):
    return subprocess.run(["git", "merge-base", "--is-ancestor", "main", pull["head"]], cwd=here.parent / "remote.git").returncode
if "mergeable_state" in answer and lacks(pull): answer["mergeable_state"] = "behind"
if merge and lacks(pull): refuse("The head branch is not up to date with the base branch (HTTP 405)")
"""
COUNT = "len((here / 'calls.jsonl').read_text().splitlines())"


@pytest.fixture
def strict(ready):
    git("config", "receive.denyNonFastForwards", "true", cwd=ready.bare)
    ready.act("n = re.search(r'slice (\\S+),', prompt)[1]\nwrite(f'{n}.py', 'x = 1\\n'); build()")
    ready.gh(STRICT)
    return ready


@pytest.fixture
def waiting(strict):
    """001-01 waits for the owner, and main has moved on since."""
    strict.run()
    strict.plan({"new.txt": "from main\n"})
    return strict


def as_the_owner_merges(world, number):
    pull = world.github["pulls"][number - 1]
    tree = git("merge-tree", "--write-tree", "main", pull["head"], cwd=world.bare)
    git("update-ref", "refs/heads/main", git("commit-tree", "-p", "main", "-m", "x", tree, cwd=world.bare), cwd=world.bare)
    git("pull", "-q", "--ff-only", "origin", "main", cwd=world.seed)
    data = world.github
    data["pulls"][number - 1].update(state="closed", merged=True)
    (world.bin / "github.json").write_text(json.dumps(data))


def later(world, files):
    """Code for a stand-in: these files get to main now."""
    world.plan(files)
    git("update-ref", "refs/heads/later", "main", cwd=world.bare)
    git("update-ref", "refs/heads/main", "main^", cwd=world.bare)
    return f"subprocess.run(['git', '--git-dir={world.bare}', 'update-ref', 'refs/heads/main', 'later'], check=True)"


def merged_in(world, slice_id="001-01"):
    """How many merges of main its branch has, and whether it is up to date."""
    branch = f"hopper/{slice_id}"
    count = int(git("rev-list", "--merges", "--count", "--first-parent", branch, cwd=world.bare))
    return count, git("merge-base", "main", branch, cwd=world.bare) == world.tip()


# 1. It is brought up to date, wherever it is on its way.
def test_one_that_waits_for_the_owner(waiting):
    before = waiting.tip("hopper/001-01")
    data = waiting.github
    data["pulls"][0].update(title="mine", body="what the owner wrote")
    (waiting.bin / "github.json").write_text(json.dumps(data))
    out = waiting.run()
    head = waiting.tip("hopper/001-01")
    assert git("rev-list", "--parents", "-1", head, cwd=waiting.bare).split() == [head, before, waiting.tip()]
    assert git("show", f"{head}:new.txt", cwd=waiting.bare) == "from main" and git("show", f"{head}:code.py", cwd=waiting.bare) == "x = 1"
    assert "001-01: waiting for the owner. tries: 1" in out and "001-01: main is merged into it" in out
    assert len(waiting.lines()) == 1 and len(reviews(waiting)) == 2 and waiting.events("ready")[1]
    asked = [c[1] for c in waiting.github["calls"] if "check-runs" in c[1]]
    assert f"/commits/{head}/" in asked[-1]
    pull, = waiting.github["pulls"]
    assert (pull["title"], pull["body"], pull["state"], pull["draft"]) == ("mine", "what the owner wrote", "open", False)


def test_one_that_waits_for_its_check(strict):
    change = later(strict, {"new.txt": "x"})
    strict.act(f"build(); {change}")
    strict.gh(STRICT + "if 'check-runs' in path and lacks({'head': 'hopper/001-01'}): answer['check_runs'] = []")
    strict.run()
    assert merged_in(strict) == (1, True) and len(strict.lines()) == len(reviews(strict)) == 1 and strict.events("ready")


def test_main_that_moves_while_there_is_no_job(strict):
    head = "git('rev-parse', 'hopper/001-01^2') if len(git('rev-list', '--merges', 'hopper/001-01')) else ''"
    strict.gh(f"if 'check-runs' in path and not ({head}):\n    answer['check_runs'] = []\n"
              f"    if not (here / 'once').exists(): (here / 'once').touch(); {later(strict, {'new.txt': 'x'})}\n" + STRICT)
    strict.run()
    assert merged_in(strict) == (1, True) and len(reviews(strict)) == 1 and strict.events("ready") and not strict.events("waits")


def test_no_review_is_paid_for_a_commit_that_is_behind(strict):
    strict.gh(STRICT + f"if 'check-runs' in path and not (here / 'once').exists(): (here / 'once').touch(); {later(strict, {'new.txt': 'x'})}")
    strict.run()
    assert merged_in(strict) == (1, True) and len(reviews(strict)) == 1 and strict.events("ready")


def test_one_that_is_to_be_merged(strict):
    strict.setting(merge="auto")
    strict.servo(f"if 'review' in given and not (here / 'once').exists(): (here / 'once').touch(); {later(strict, {'new.txt': 'x'})}")
    assert "001-01: merged" in strict.run()
    assert len(merges(strict)) == 1 and len(reviews(strict)) == 2 and len(strict.lines()) == 1
    assert git("show", "main:new.txt", cwd=strict.bare) == "x" and git("show", "main:code.py", cwd=strict.bare) == "x = 1"


def test_main_that_moves_as_it_is_merged(strict):
    strict.setting(merge="auto")
    change = later(strict, {"new.txt": "x"})
    strict.gh(f"if merge and not (here / 'once').exists(): (here / 'once').touch(); {change}\n" + STRICT)
    assert "001-01: merged" in strict.run()
    assert len(merges(strict)) == 2 and git("show", "main:new.txt", cwd=strict.bare) == "x"


def test_github_may_be_late_to_see_that_it_is_up_to_date(waiting):
    waiting.gh(STRICT + "if 'mergeable_state' in answer: answer['mergeable_state'] = 'behind'")
    for _ in range(2):
        waiting.run()
        assert merged_in(waiting) == (1, True)
    assert len(reviews(waiting)) == 2 and len(waiting.events("ready")) == 2


# 2. One in each run.
def test_the_first_of_those_that_wait(strict):
    strict.plan({"001-02": a_slice(), "001-03": a_slice()})
    strict.act("n = re.search(r'slice (\\S+),', prompt)[1]\npath = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\n"
               "write(path, open(path).read().replace('ready', 'done')); write(f'{n}.py', 'x'); commit()")
    strict.run("run", "--all")
    assert len(strict.events("ready")) == 3
    strict.plan({"new.txt": "x", "001-04": a_slice()})
    strict.gh(STRICT + "if parts == ['pulls'] and method == 'POST' and 'opened' not in data: data['opened'] = git('rev-list', '--count', 'hopper/001-01')")
    strict.run("run", "--all")
    assert [merged_in(strict, x) for x in ("001-01", "001-02", "001-03")] == [(1, True), (0, False), (0, False)]
    assert len(strict.lines()) == 4 and len(reviews(strict)) == 5
    order = [(e["what"], e["slice"]) for e in strict.log if e["what"] in ("taken", "claim")][-3:]
    assert order == [("taken", "001-01"), ("claim", "001-04"), ("taken", "001-04")]
    strict.run("run", "--all")  # the owner can merge the first now, and that would put any other behind again
    assert len(reviews(strict)) == 5 and merged_in(strict, "001-02") == (0, False)
    as_the_owner_merges(strict, 1)
    strict.run("run", "--all")
    assert [merged_in(strict, x) for x in ("001-02", "001-03", "001-04")] == [(1, True), (0, False), (0, False)]


def test_one_that_is_up_to_date_keeps_all_others_as_they_are(strict):
    strict.run()
    strict.plan({"001-02": a_slice()})
    strict.act("n = re.search(r'slice (\\S+),', prompt)[1]\nwrite(f'{n}.py', 'x'); build()")
    strict.gh(STRICT + "if 'mergeable_state' in answer and pull['number'] == 1: answer['mergeable_state'] = 'clean'")
    strict.run()  # builds 001-02
    strict.gh(STRICT)
    strict.run()
    assert merged_in(strict, "001-01") == (0, False) and merged_in(strict, "001-02") == (0, True) and len(reviews(strict)) == 2


def test_one_that_conflicts_does_not_hold_up_the_next(strict):
    strict.run()
    strict.gh("")
    strict.plan({"001-02": a_slice()})
    strict.act("path = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\nwrite(path, open(path).read().replace('ready', 'done')); write('b', 'x'); commit()")
    strict.run()
    strict.gh(STRICT)
    strict.plan({"code.py": "x = 5\n"})
    before = strict.tip("hopper/001-01")
    out = strict.run()
    assert "001-01: it conflicts with main" in out and strict.tip("hopper/001-01") == before and merged_in(strict, "001-02") == (1, True)


def test_github_may_need_a_moment_to_know(waiting):
    waiting.gh(STRICT + "if 'mergeable_state' in answer and not (here / 'once').exists(): (here / 'once').touch(); answer['mergeable_state'] = 'unknown'")
    waiting.run()
    assert merged_in(waiting) == (1, True)


def test_what_github_does_not_know_is_not_touched(waiting):
    waiting.gh("if 'mergeable_state' in answer: answer['mergeable_state'] = 'unknown'")
    waiting.run()
    assert merged_in(waiting) == (0, False) and len(reviews(waiting)) == 1


# 3. It is no try.
def test_a_check_that_fails_then_is_a_failed_try(waiting):
    head = waiting.tip("hopper/001-01")
    waiting.gh(STRICT + f"if 'check-runs' in path and {head!r} not in path and {COUNT} == 1: answer['check_runs'][0].update(conclusion='failure')")
    assert "001-01: waiting for the owner. tries: 2" in waiting.run()
    first, second = waiting.lines()
    assert "new.txt" in second["files"] and f"main={waiting.tip()}" in second["git"]["branch --format=%(refname:short)=%(objectname)"]
    assert "Its work is on this branch" in second["prompt"] and merged_in(waiting) == (1, True)


def test_a_review_that_fails_then_leaves_it_stuck_if_no_try_is_left(waiting):
    waiting.act("subtype, code = 'error_during_execution', 1")
    waiting.servo("if 'review' in given: code = 1; answer.update(verdict='fail', blockers=['it is wrong'])")
    assert "001-01: stuck. tries: 2" in waiting.run()
    assert len(waiting.lines()) == 2


# 4. The merge.
def test_nothing_of_the_project_or_the_owner_runs(waiting):
    mark = waiting.tmp / "ran"
    script = f"#!/bin/sh\ntouch {mark}\n"
    hooks = waiting.work / ".git/hooks"
    hooks.mkdir(exist_ok=True)
    for name in ("pre-merge-commit", "commit-msg", "post-merge", "pre-push", "reference-transaction", "post-commit", "prepare-commit-msg"):
        (hooks / name).write_text(script)
        (hooks / name).chmod(0o755)
    git("config", "core.hooksPath", str(hooks), cwd=waiting.work)
    git("config", "merge.default", "own", cwd=waiting.work)
    for name in ("own", "union", "text"):
        git("config", f"merge.{name}.driver", f"touch {mark}", cwd=waiting.work)
    everything = waiting.tmp / "config"
    everything.write_text(f'[merge "own"]\n driver = touch {mark}\n[merge]\n renormalize = true\n[filter "own"]\n clean = touch {mark}\n smudge = touch {mark}\n'
                          "[core]\n attributesFile = " + str(waiting.tmp / "attributes") + "\n")
    (waiting.tmp / "attributes").write_text("* merge=own filter=own\n")
    waiting.plan({".gitattributes": "* merge=own filter=own\n", waiting.path("001-01"): None})
    waiting.plan({waiting.path("001-01"): a_slice(title="A discount") + "\nMore.\n\nAnd more.\n"})  # changed on both sides
    waiting.run(GIT_CONFIG_GLOBAL=str(everything))
    assert merged_in(waiting) == (1, True) and not mark.exists()
    text = git("show", f"hopper/001-01:{waiting.path('001-01')}", cwd=waiting.bare)
    assert "status: done" in text and "And more." in text


def test_a_conflict_leaves_it_as_it_is(waiting):
    waiting.plan({"code.py": "x = 5\n"})
    before, pulls = waiting.tip("hopper/001-01"), waiting.github["pulls"]
    out = waiting.run()
    assert "001-01: it conflicts with main" in out and "001-01: waiting for the owner" in out
    assert waiting.tip("hopper/001-01") == before and waiting.github["pulls"] == pulls and len(reviews(waiting)) == len(waiting.lines()) == 1
    status = waiting.run("status")
    assert "it conflicts with main" in status and "it is behind main" not in status  # that it is behind goes without saying


def test_a_conflict_before_it_is_ready(strict):
    strict.setting(merge="auto")
    strict.servo(f"if 'review' in given: {later(strict, {'code.py': 'x = 5'})}")
    out = strict.run()
    assert "it conflicts with main" in out and "001-01: not finished" in out and merged_in(strict)[0] == 0
    assert not strict.events("failed") and len(strict.lines()) == 1


# 5. Whose work it is.
@pytest.mark.parametrize("bad", [False, True])
def test_a_later_try_is_judged_for_its_own_changes_only(waiting, bad):
    waiting.plan({"servo.json": {**SERVO, "review": REVIEW, "timeout_minutes": 9}, ".claude/x.md": "main's", ".github/workflows/x.yml": "main's"})
    waiting.act(CALLS + f"write('b', str(calls)); write('servo.json', '{{}}') if {bad} else None; commit()")
    waiting.servo("if 'review' in given and sum('review' in x for x in open(here / 'servo-calls.jsonl')) == 2:\n"
                  "    code = 1; answer.update(verdict='fail', blockers=['b is missing'])")
    out = waiting.run()
    assert len(waiting.lines()) == 2 and ".claude" in " ".join(waiting.lines()[1]["files"])
    reasons = [e["reason"] for e in waiting.events("failed")]
    if bad:
        assert "001-01: stuck" in out and reasons[1] == "changes servo.json, which no worker may"
    else:
        assert "001-01: waiting for the owner. tries: 2" in out and len(reasons) == 1


def test_a_new_rule_on_main_is_the_checks_to_hold(waiting):
    """The merge is pushed all the same, so that the next worker has main's changes and isn't blamed for them."""
    waiting.plan({"servo.json": {**SERVO, "review": REVIEW, "timeout_minutes": 9}, "new.txt": "x"})
    waiting.act("write('b', 'x'); commit()")
    waiting.servo("if '--title' in given and 'b' not in git('ls-tree', '--name-only', given['--head']).split():\n"
                  "    code = 1; answer.update(verdict='fail', reasons=['FAILED a new rule'])")
    waiting.gh(STRICT + f"if 'check-runs' in path and {COUNT} == 1: answer['check_runs'][0].update(conclusion='failure')")
    assert "001-01: waiting for the owner. tries: 2" in waiting.run()
    assert "new.txt" in waiting.lines()[1]["files"] and len(waiting.events("failed")) == 1 and merged_in(waiting) == (1, True)


# 6. What is left alone.
def test_what_was_accepted_without_a_review_stays(strict):
    strict.servo("if 'review' in given: answer.update(round=0, why='accepted by bob: fine')")
    strict.run()
    strict.plan({"new.txt": "x", "001-02": a_slice()})
    strict.servo("")
    strict.act("path = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\nwrite(path, open(path).read().replace('ready', 'done')); write('b', 'x'); commit()")
    strict.run()
    strict.plan({"newer.txt": "x"})
    strict.run()
    assert merged_in(strict) == (0, False) and merged_in(strict, "001-02") == (1, True)
    assert "passed without a review" in strict.run("status")


def test_nor_is_it_touched_before_it_is_handed_over(strict):
    strict.servo("if 'review' in given: answer.update(round=0, why='accepted by bob: fine')")
    strict.gh(STRICT + "if method == 'READY': refuse('HTTP 502')")
    strict.run()
    strict.plan({"new.txt": "x"})
    strict.gh(STRICT)
    strict.run()
    assert merged_in(strict) == (0, False) and strict.events("ready") and len(reviews(strict)) == 1


def test_nor_while_it_waits_for_a_job(strict):
    strict.servo("if 'review' in given: answer.update(round=0, why='accepted by bob: fine')")
    strict.gh(STRICT + "if method == 'READY': refuse('HTTP 502')")
    strict.run()
    strict.plan({"new.txt": "x"})
    strict.gh(STRICT + "if 'check-runs' in path: answer['check_runs'] = []")
    strict.run()
    assert merged_in(strict) == (0, False)


@pytest.mark.parametrize("act,state", [("write('docs/decisions/adr-0007-x.md', 'x'); commit()", "stopped at a decision"),
                                       ("build() if not os.path.exists('code.py') else None", "stuck")])
def test_a_stopped_or_stuck_one_stays(strict, act, state):
    strict.act(act)
    strict.gh(STRICT + "if 'check-runs' in path: answer['check_runs'][0].update(conclusion='failure')")
    assert f"001-01: {state}" in strict.run()
    strict.plan({"new.txt": "x"})
    strict.gh(STRICT)
    before = strict.tip("hopper/001-01")
    assert f"001-01: {state}" in strict.run()
    assert strict.tip("hopper/001-01") == before and not reviews(strict)


MINE = "git('update-ref', 'refs/heads/hopper/001-01', git('commit-tree', '-p', 'hopper/001-01', '-m', 'mine', 'hopper/001-01^{tree}'))"


def test_a_branch_that_somebody_pushed_to_stays(waiting):
    commit = git("commit-tree", "-p", "hopper/001-01", "-m", "mine", "hopper/001-01^{tree}", cwd=waiting.bare)
    git("update-ref", "refs/heads/hopper/001-01", commit, cwd=waiting.bare)
    assert "001-01: changed by somebody" in waiting.run()
    assert waiting.tip("hopper/001-01") == commit and len(reviews(waiting)) == 1


def test_nor_one_that_somebody_pushes_to_just_then(waiting):
    """After hopper has made the merge, and before it pushes that."""
    waiting.gh(STRICT + f"if parts == ['pulls'] and method == 'GET': {MINE}")
    assert "001-01: changed by somebody" in waiting.run()
    assert git("log", "-1", "--format=%s", "hopper/001-01", cwd=waiting.bare) == "mine"
    assert len(waiting.lines()) == 1 and not waiting.events("failed")


# 7. Killed at any point.
@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize("n", range(1, 15))
def test_killed_as_it_is_brought_up_to_date(waiting, n, when):
    calls = len(waiting.github["calls"])
    (waiting.bin / "kill-at").write_text(f"{calls + n} {when}")
    first = waiting.start("run")
    out = first.communicate(timeout=60)[0]
    assert first.returncode == (-9 if n < 14 else 0), out  # 14 is one more than it needs
    (waiting.bin / "kill-at").unlink()
    assert "001-01: waiting for the owner. tries: 1" in waiting.run()
    assert merged_in(waiting) == (1, True) and len(waiting.lines()) == 1 and len(waiting.github["pulls"]) == 1
    assert git("show", "hopper/001-01:code.py", cwd=waiting.bare) == "x = 1"


@pytest.mark.parametrize("moved", [False, True])
def test_killed_between_the_log_and_the_push(waiting, moved):
    before = waiting.tip("hopper/001-01")
    waiting.gh(STRICT + "if parts == ['pulls'] and method == 'GET': kill[:] = [str(len(data['calls'])), 'after']")
    waiting.start("run").communicate(timeout=60)
    assert waiting.tip("hopper/001-01") == before and waiting.events("taken")[1]["base"] == waiting.tip()
    git("gc", "-q", "--prune=now", cwd=waiting.work / ".git/hopper/repo.git")
    waiting.gh(STRICT)
    if moved:
        waiting.plan({"newer.txt": "x"})
    assert "001-01: waiting for the owner. tries: 1" in waiting.run()
    assert merged_in(waiting) == (1 + moved, True) and len(waiting.lines()) == 1


def test_a_review_that_does_not_fit_in_the_day_waits(strict):
    strict.plan({"001-02": a_slice()})
    strict.act("path = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\nn = re.search(r'slice (\\S+),', prompt)[1]\n"
               "write(path, open(path).read().replace('ready', 'done')); write(f'{n}.py', 'x'); commit()")
    strict.run("run", "--all")
    strict.setting(max_usd_per_day=2.0)
    strict.plan({"servo.json": {**SERVO, "review": {**REVIEW, "max_usd": 0.7}}})  # $0.70 is used
    for _ in range(2):
        assert "the day's limit" in ends(strict.run())["001-01"]
        assert merged_in(strict) == (1, True) and merged_in(strict, "001-02") == (0, False) and len(reviews(strict)) == 2
        assert [e["slice"] for e in strict.events("taken") if e.get("base")] == ["001-01"]  # and nothing is begun with the other
    strict.setting(max_usd_per_day=2.2)
    strict.run()
    assert len(reviews(strict)) == 3 and len(strict.lines()) == 2 and merged_in(strict, "001-01")[0] == 2


# 8. The status.
def test_the_status_says_it(strict):
    strict.plan({"001-02": a_slice()})
    strict.act("path = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\nn = re.search(r'slice (\\S+),', prompt)[1]\n"
               "write(path, open(path).read().replace('ready', 'done')); write(f'{n}.py', 'x'); commit()")
    strict.run("run", "--all")
    assert "behind" not in strict.run("status")
    strict.plan({"new.txt": "x"})
    before = [strict.tip(f"hopper/001-0{n}") for n in (1, 2)], strict.log
    out = strict.run("status")
    first, second = re.split("\n(?=001-02)", out)
    assert "001-01: waiting for the owner. tries: 1" in first and "it is behind main" in first
    assert "next: the next `hopper run` brings it up to date, and has it checked and reviewed again" in first
    assert "it is behind main" in second and "next: hopper brings it up to date when no other one waits that can be merged" in second
    assert ([strict.tip(f"hopper/001-0{n}") for n in (1, 2)], strict.log) == before
    rows = json.loads(strict.run("status", "--json"))["slices"]
    assert [(r["state"], r["reason"]) for r in rows] == [("waiting for the owner", "it is behind main")] * 2


# After a fresh review.
@pytest.mark.parametrize("place", [".github/workflows/ci.yml", "acceptance/helper.py"])
def test_a_file_that_main_moved_does_not_take_a_workers_change_along(strict, place):
    lines = "".join(f"line {n}\n" for n in range(20))
    strict.plan({"tools/thing.txt": lines})
    strict.act("open('tools/thing.txt', 'a').write('from the worker\\n'); build()")
    strict.run()
    before = strict.tip("hopper/001-01")
    git("rm", "-q", "tools/thing.txt", cwd=strict.seed)
    strict.plan({place: lines})
    assert "tools/thing.txt" not in git("ls-tree", "-r", "--name-only", "main", cwd=strict.bare)
    assert "001-01: it conflicts with main, or main has moved a file that it changes" in strict.run()
    assert strict.tip("hopper/001-01") == before and len(reviews(strict)) == 1
    assert "solve the conflict" in strict.run("status")


@pytest.fixture(params=["this git", "a git before 2.50"])
def any_git(strict, request):
    """git before 2.50 follows renames whatever `merge.renames` says. The stand-in has a newer one do so too."""
    if request.param != "this git":
        (strict.bin / "git").write_text('#!/bin/sh\nfor x; do shift; [ "$x" = merge.renames=false ] && x=merge.renames=true; set -- "$@" "$x"; done\n'
                                        f'exec "{shutil.which("git")}" "$@"\n')
        (strict.bin / "git").chmod(0o755)
    return strict


LINES = "".join(f"line {n}\n" for n in range(20))


@pytest.mark.parametrize("worker,main", [
    ("open('tools/thing.txt', 'a').write('from the worker\\n')", {"tools/thing.txt": None, ".github/workflows/ci.yml": LINES}),
    ("os.rename('tools/thing.txt', 'thing.txt')", {"tools/thing.txt": LINES + "from main\n"})])
def test_no_git_takes_a_change_along_to_where_the_other_side_moved_the_file(any_git, worker, main):
    any_git.plan({"tools/thing.txt": LINES})
    any_git.act(f"{worker}; build()")
    any_git.run()
    before = any_git.tip("hopper/001-01")
    any_git.plan(main)
    assert "001-01: it conflicts with main, or main has moved a file that it changes" in any_git.run()
    assert any_git.tip("hopper/001-01") == before and len(reviews(any_git)) == 1


def test_what_only_one_side_moved_or_changed_is_no_conflict(any_git):
    """Also not if both make the same change, or change two places of one file."""
    any_git.plan({"a.txt": LINES, "b.txt": LINES + "b\n", "both.txt": LINES, "same.txt": "x", "gone.txt": "gone"})
    any_git.act("os.rename('b.txt', 'b2.txt'); write('both.txt', 'top\\n' + open('both.txt').read()); write('same.txt', 'y'); os.remove('gone.txt'); build()")
    any_git.run()
    any_git.plan({"a.txt": None, "a2.txt": LINES, "both.txt": LINES + "end\n", "same.txt": "y", "gone.txt": None, "caf\u00e9 \n.txt": "new"})
    any_git.run()
    assert merged_in(any_git) == (1, True)
    files = git("ls-tree", "--name-only", "hopper/001-01", cwd=any_git.bare).split("\n")
    assert {"a2.txt", "b2.txt", "same.txt"} <= {*files} and not {"a.txt", "b.txt", "gone.txt"} & {*files}
    assert git("show", "hopper/001-01:both.txt", cwd=any_git.bare) == f"top\n{LINES}end"


def test_main_that_never_rests_costs_one_more_review_in_a_run(strict):
    """Each review ends with main moved on. The owner gets it after one update, and the next run brings it up to date again."""
    there = f"git('--git-dir={strict.bare}', "
    strict.servo(f"if 'review' in given:\n    new = {there}'commit-tree', '-p', 'main', '-m', 'x', 'main^{{tree}}').strip()\n"
                 f"    {there}'update-ref', 'refs/heads/main', new)")
    for n in (1, 2):
        assert "001-01: waiting for the owner. tries: 1" in strict.run()
        assert merged_in(strict) == (n, False) and len(reviews(strict)) == n + 1 and len(strict.lines()) == 1


def test_no_review_is_paid_for_while_github_does_not_know(strict):
    change = later(strict, {"new.txt": "x"})
    strict.gh(STRICT + f"if 'check-runs' in path and not (here / 'once').exists(): (here / 'once').touch(); {change}\n"
              "elif 'mergeable_state' in answer and (here / 'once').exists() and not (here / 'twice').exists():\n"
              "    (here / 'twice').touch(); answer['mergeable_state'] = 'unknown'")
    strict.run()
    assert (strict.bin / "twice").exists() and merged_in(strict) == (1, True) and len(reviews(strict)) == 1


def test_one_that_is_closed_just_then_gets_no_second_pull_request(waiting):
    waiting.gh(STRICT + "if '/pulls?head=' in path: data['pulls'][0]['state'] = 'closed'; answer = []")
    before = waiting.tip("hopper/001-01")
    waiting.run()
    assert len(waiting.github["pulls"]) == 1 and len(reviews(waiting)) == 1 and waiting.tip("hopper/001-01") == before


@pytest.mark.parametrize("merge", ["owner", "auto"])
def test_no_review_is_paid_for_what_conflicts_with_main(strict, merge):
    strict.setting(merge=merge)
    strict.gh("if 'mergeable_state' in answer: answer['mergeable'] = False")
    out = strict.run()
    assert "it conflicts with main" in out and "001-01: not finished" in out and not reviews(strict) and strict.events("checked")
    strict.gh(STRICT)
    assert "001-01: " + {"owner": "waiting for the owner", "auto": "merged"}[merge] in strict.run()
    assert len(reviews(strict)) == len(strict.lines()) == 1
