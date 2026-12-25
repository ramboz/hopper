"""Slice 001-04: publish a passed run as a draft pull request."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import env, git, jig_status, remote_ref, remote_refs
from test_run import all_records, records, run_pass

PR = "https://github.com/acme/calc/pull/7"


def published(w):
    """(the remote claim branch's SHA, the worktree's HEAD) for slice 001-01."""
    wt = Path(w.repo.work) / ".hopper" / "worktrees" / "001-01"
    return (remote_ref(w.repo.bare, "refs/heads/hopper/001-01"),
            git("rev-parse", "HEAD", cwd=wt))


def creates(w):
    return [c for c in w.servo.gh_calls() if c[:1] == ["api"] and "POST" in c]


def fields(call):
    """The `-f`/`-F` fields of a `gh api` call, as a dict."""
    return dict(v.split("=", 1) for f, v in zip(call, call[1:]) if f in ("-f", "-F"))


def good(w, **servo):
    """A ready slice whose worker commits work, marks it done, and servo records `pass`."""
    w.ready("001-01")
    w.jig.set_worktree(jig_status(("001-01", "done")))
    w.servo.configure(**{"001-01": servo})
    w.servo.host_actions("commit")


# AC 1, 2, 5, 9, 10: a passed run with commits is pushed and opened as one draft.
def test_a_passed_run_is_pushed_and_opened_as_a_draft(world):
    good(world)
    main_before = remote_ref(world.repo.bare, "refs/heads/main")
    r = run_pass(world)
    assert r.returncode == 0, r
    remote, head = published(world)
    assert remote == head  # the worker's commit reached hopper/001-01
    assert remote_ref(world.repo.bare, "refs/heads/main") == main_before
    assert [line.split()[0] for line in remote_refs(world.repo.bare).splitlines()] == [
        "refs/heads/hopper/001-01", "refs/heads/main"]
    (create,) = creates(world)
    assert create[:3] == ["api", "-X", "POST"] and create[3].endswith("/pulls")
    opt = fields(create)
    assert opt["draft"] == "true"
    assert opt["head"] == "hopper/001-01" and opt["base"] == "main"
    assert opt["title"] == "feat(calc): the work"
    body = opt["body"]
    assert "001-01" in body and "run00101" in body
    assert "unattended" in body and "pass" in body and "No person has reviewed" in body
    assert str(world.repo.tmp) not in body and "/tmp" not in body
    rec = records(world)[-1]
    assert rec["outcome"] == "launched" and rec["publish"] == "draft-opened" and rec["pr"] == PR
    endpoints = [a for c in world.servo.gh_calls() for a in c if a.startswith("repos/")]
    assert endpoints and all(e.split("?")[0].endswith("/pulls") for e in endpoints), endpoints
    assert not [c for c in world.servo.gh_calls() if "PUT" in c or "PATCH" in c]


# AC 2: only exit 0 with servo's `pass` for this run id publishes.
@pytest.mark.parametrize("end", ["env_error", "plateau", "cap", None])
def test_no_pass_publishes_nothing(world, end):
    good(world, end=end)
    r = run_pass(world)
    assert r.returncode == 0, r
    assert published(world)[0] != published(world)[1]  # nothing pushed
    assert creates(world) == []
    rec = records(world)[-1]
    assert rec["publish"] == "not-passed" and rec["pr"] is None and rec["reasons"]


def test_a_non_zero_exit_publishes_nothing(world):
    good(world)
    world.servo.host_exit(1)
    assert run_pass(world).returncode == 0
    assert published(world)[0] != published(world)[1]  # nothing pushed
    assert creates(world) == [] and records(world)[-1]["publish"] == "not-passed"


def test_a_pass_for_another_run_publishes_nothing(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"end": "plateau"}})
    world.servo.host_actions("commit")
    world.servo.status('{"runs": [{"run_id": "someoneelse", "end": "pass"}, '
                       '{"run_id": "run00101", "end": "plateau"}]}')
    assert run_pass(world).returncode == 0
    assert creates(world) == [] and records(world)[-1]["publish"] == "not-passed"


@pytest.mark.parametrize("raw,code", [("not json", 0), ('{"runs": 3}', 0), ("{}", 2)])
def test_a_broken_spend_status_publishes_nothing(world, raw, code):
    good(world)
    world.servo.status(raw, code)
    assert run_pass(world).returncode == 0
    assert creates(world) == [] and records(world)[-1]["publish"] == "not-passed"


# AC 3: unclean worktree, HEAD off the claim branch, or no new commit -> nothing.
@pytest.mark.parametrize("actions,expected", [
    (("commit", "untracked"), "unclean"),
    (("commit", "modified"), "unclean"),
    (("commit", "detach"), "unclean"),
    ((), "no-commits"),
])
def test_unpublishable_worktrees(world, actions, expected):
    world.ready("001-01")
    world.servo.host_actions(*actions)
    assert run_pass(world).returncode == 0
    assert remote_ref(world.repo.bare, "refs/heads/hopper/001-01") == remote_ref(
        world.repo.bare, "refs/heads/main")
    assert creates(world) == []
    assert records(world)[-1]["publish"] == expected


def test_ignored_files_do_not_count(world):
    world.ready("001-01")
    ignore = ["sh", "-c", "mkdir -p .servo/runs && echo x > .servo/runs/r.json && "
              "echo '.servo/runs/' >> \"$(git rev-parse --git-common-dir)/info/exclude\""]
    world.servo.host_actions("commit", ignore)
    assert run_pass(world).returncode == 0
    assert records(world)[-1]["publish"] == "draft-opened"


# AC 4: a normal push of hopper/<id> only; a moved or gone claim pushes nothing.
def test_a_moved_claim_is_not_pushed(world):
    good(world)
    # While the worker runs, someone else moves the claim branch on the remote.
    world.servo.host_actions("commit", ["sh", "-c",
        f"cd {world.repo.seed} && git commit -q --allow-empty -m other && "
        "git push -q -f origin HEAD:refs/heads/hopper/001-01"])
    assert run_pass(world).returncode == 0
    moved = remote_ref(world.repo.bare, "refs/heads/hopper/001-01")
    assert moved != published(world)[1]
    assert creates(world) == [] and records(world)[-1]["publish"] == "claim-moved"


def test_a_released_claim_is_not_pushed(world):
    good(world)
    world.servo.host_actions("commit", ["git", "-C", str(world.repo.seed), "push", "-q",
                                        "origin", ":refs/heads/hopper/001-01"])
    assert run_pass(world).returncode == 0
    assert remote_ref(world.repo.bare, "refs/heads/hopper/001-01") is None
    assert records(world)[-1]["publish"] == "claim-moved"


def test_the_push_is_normal(world, tmp_path):
    good(world)
    bindir = tmp_path / "gitlog"
    bindir.mkdir()
    real = subprocess.run(["sh", "-c", "command -v git"], capture_output=True,
                          text=True).stdout.strip()
    log = tmp_path / "git.log"
    (bindir / "git").write_text(f"#!/bin/sh\nprintf '%s\\0' \"$@\" >> '{log}'\n"
                                f"printf '\\n' >> '{log}'\nexec '{real}' \"$@\"\n")
    (bindir / "git").chmod(0o755)
    r = subprocess.run([sys.executable, "-m", "hopper", "run", "--once", "--host", "claude",
                        "--budget-usd", "5"], cwd=world.repo.work, capture_output=True,
                       text=True, env={**env(world.servo.bin), "HOPPER_JIG": world.jig.cmd,
                                       "PATH": f"{bindir}:{world.servo.bin}:{os.environ['PATH']}"})
    assert r.returncode == 0, r
    pushes = [c.rstrip("\0").split("\0") for c in log.read_text().splitlines()
              if c and "push" in c.split("\0")]
    publish = [p for p in pushes if not any(a.startswith("--force-with-lease") for a in p)]
    assert len(publish) == 1, pushes
    (push,) = publish
    assert not any(a in ("-f", "--force", "--mirror", "--all", "--tags") or a.startswith("--force")
                   or a.startswith("+") for a in push), push
    assert push[-1] == "hopper/001-01:refs/heads/hopper/001-01", push


# AC 6: an open pull request for the branch is reused, not duplicated.
def test_an_existing_draft_is_not_duplicated(world):
    good(world)
    world.servo.gh(open=["https://github.com/acme/calc/pull/3"])
    assert run_pass(world).returncode == 0
    assert creates(world) == []
    rec = records(world)[-1]
    assert rec["publish"] == "draft-exists" and rec["pr"] == "https://github.com/acme/calc/pull/3"


# AC 7: push failure -> no draft, exit 2; draft failure -> branch stays pushed, exit 2.
def test_a_failed_push_opens_no_draft(world):
    good(world)
    hook = world.repo.bare / "hooks" / "update"
    hook.write_text('#!/bin/sh\n[ "$2" = "0000000000000000000000000000000000000000" ] && '
                    'exit 0\necho "updates refused" >&2; exit 1\n')
    hook.chmod(0o755)
    r = run_pass(world)
    assert r.returncode == 2, r
    assert creates(world) == [] and world.servo.gh_calls() == []
    rec = records(world)[-1]
    assert rec["publish"] == "push-failed" and rec["reasons"]
    assert "push" in r.stderr


@pytest.mark.parametrize("gh", ["refused", "not logged in", "missing"])
def test_a_failed_draft_keeps_the_branch_pushed(world, gh):
    good(world)
    extra = {}
    if gh == "refused":
        world.servo.gh(create_fail="pull request create failed: refused")
    elif gh == "not logged in":
        world.servo.gh(list_fail=True)
    else:
        extra = {"HOPPER_GH": str(world.repo.tmp / "no-gh")}
    from conftest import hopper
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5", cwd=world.repo.work,
               path_prefix=world.servo.bin, env_extra={"HOPPER_JIG": world.jig.cmd, **extra})
    assert r.returncode == 2, r
    remote, head = published(world)
    assert remote == head
    rec = records(world)[-1]
    assert rec["publish"] == "draft-failed" and rec["pr"] is None and rec["reasons"]
    assert "draft" in r.stderr


# AC 8: worktree, commits and claim stay.
def test_publishing_leaves_worktree_and_claim(world):
    good(world)
    run_pass(world)
    wt = Path(world.repo.work) / ".hopper" / "worktrees" / "001-01"
    assert wt.is_dir() and git("rev-parse", "--abbrev-ref", "HEAD", cwd=wt) == "hopper/001-01"
    assert not [c for c in world.servo.calls() if c[:2] == ["spend", "record"]]
    assert remote_ref(world.repo.bare, "refs/heads/hopper/001-01") is not None


# AC 9: no slice status change.
def test_publishing_changes_no_slice_status(world):
    good(world)
    tracked = git("status", "--porcelain", "--untracked-files=no", cwd=world.repo.work)
    run_pass(world)
    assert git("status", "--porcelain", "--untracked-files=no", cwd=world.repo.work) == tracked


# AC 10: publish and pr on every line; null where nothing was launched.
def test_publish_fields_on_every_line(world):
    world.jig.set('{"version": 1, "specs": []}')
    run_pass(world)
    rec = records(world)[-1]
    assert rec["outcome"] == "nothing-ready" and rec["publish"] is None and rec["pr"] is None


def test_launch_failed_has_null_publish(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"raw": "env PEGBOARD_RUN_ID=run00101 claude -p 'x"}})
    assert run_pass(world).returncode == 2
    rec = records(world)[-1]
    assert rec["outcome"] == "launch-failed" and rec["publish"] is None


# AC 11: no token is asked for or written.
def test_no_token_in_output_or_record(world):
    good(world)
    secret = "ghp_" + "x" * 36
    from conftest import hopper
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5", cwd=world.repo.work,
               path_prefix=world.servo.bin,
               env_extra={"HOPPER_JIG": world.jig.cmd, "GH_TOKEN": secret,
                          "GITHUB_TOKEN": secret})
    assert r.returncode == 0, r
    text = (Path(world.repo.work) / ".hopper" / "passes.jsonl").read_text()
    assert secret not in text + r.stdout + r.stderr
    assert not [c for c in world.servo.gh_calls() if "auth" in c or "--with-token" in c]


# AC 13: a `started` line before the command runs; a killed pass leaves only it.
def test_a_launched_pass_writes_started_then_its_end(world):
    good(world)
    run_pass(world)
    started, end = all_records(world)
    assert started["outcome"] == "started" and started["exit"] is None
    assert started["publish"] is None and started["pr"] is None
    assert started["run_id"] == end["run_id"] == "run00101"
    assert started["branch"] == "hopper/001-01" and started["command"] == end["command"]
    assert end["outcome"] == "launched"


def test_a_pass_that_never_launches_writes_one_line(world):
    world.ready("001-01")
    world.servo.configure(**{"001-01": {"refuse": "unapproved_ready"}})
    run_pass(world)
    assert [r["outcome"] for r in all_records(world)] == ["launch-refused"]


def test_a_killed_pass_leaves_its_started_line(world):
    world.ready("001-01")
    world.servo.host_actions("sleep")
    proc = subprocess.Popen([sys.executable, "-m", "hopper", "run", "--once", "--host",
                             "claude", "--budget-usd", "5"], cwd=world.repo.work,
                            env={**env(world.servo.bin), "HOPPER_JIG": world.jig.cmd},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    for _ in range(400):  # wait until the worker itself is running
        if world.servo.hosts():
            break
        time.sleep(0.05)
    assert world.servo.hosts(), "the worker never started"
    os.killpg(proc.pid, signal.SIGKILL)
    proc.wait(timeout=10)
    lines = all_records(world)
    assert [r["outcome"] for r in lines] == ["started"]
    assert lines[0]["run_id"] == "run00101"


# Review of 692bad9: a git failure after servo's `pass` is a publish error (exit 2,
# `push-failed`), not `not-passed`.
def test_a_git_failure_after_a_pass_is_an_error(world):
    good(world)
    world.servo.host_actions("commit", ["mv", str(world.repo.bare), str(world.repo.bare) + ".gone"])
    r = run_pass(world)
    assert r.returncode == 2, r
    rec = records(world)[-1]
    assert rec["publish"] == "push-failed" and rec["reasons"][0].startswith("git: ")
    assert creates(world) == []


def test_head_on_another_branch_is_unclean(world):
    world.ready("001-01")
    world.servo.host_actions("commit", ["git", "checkout", "-q", "-b", "elsewhere"])
    assert run_pass(world).returncode == 0
    assert records(world)[-1]["publish"] == "unclean"


# B-end-line-start-time (RUN-002 F6): the line a pass ends with is stamped when it is
# written, so it says when the run ended, not when the pass started.
def test_the_end_line_is_stamped_when_written(world):
    good(world)
    world.servo.host_actions("commit", "pause")
    run_pass(world)
    started, end = all_records(world)
    assert started["outcome"] == "started" and end["outcome"] == "launched"
    assert end["at"] > started["at"], (started["at"], end["at"])


# B-draft-needs-graphql (RUN-002 F1): `gh pr list` and `gh pr create` use GraphQL, which
# a Claude Code cloud session refuses, so a passed run there recorded `draft-failed`.
# hopper now uses the REST API (`gh api .../pulls`), which works wherever gh does.
def test_a_draft_opens_where_graphql_is_refused(world):
    good(world)
    r = run_pass(world)
    assert r.returncode == 0, r
    rec = records(world)[-1]
    assert rec["publish"] == "draft-opened" and rec["pr"] == PR, rec
    assert not [c for c in world.servo.gh_calls() if c[:1] == ["pr"]]
    (listing,) = [c for c in world.servo.gh_calls() if c[:1] == ["api"] and "POST" not in c]
    assert "/pulls?" in listing[1] and "head=" in listing[1] and "state=open" in listing[1]


def test_repo_slug_from_a_github_remote():
    from hopper.publish import repo_slug
    for url in ("https://github.com/acme/calc.git", "https://github.com/acme/calc",
                "git@github.com:acme/calc.git", "ssh://git@github.com/acme/calc/"):
        assert repo_slug(url) == "acme/calc", url
    assert repo_slug("/tmp/remote.git") is None
    assert repo_slug("https://gitlab.com/acme/calc.git") is None


# B-draft-hides-unfinished-slice (issue 15): a passed run whose slice is not `done` on the
# claim branch still opens its draft, which says so first; the pass record says so too.
PLAIN = ("Slice 001-01, servo run run00101.\n\n"
         "Built unattended by hopper: servo recorded a pass for this run. "
         "No person has reviewed it yet.")
UNFINISHED = ("**This slice is not finished:** its status on this branch is `ready`, not `done`. "
              "CI may have skipped this slice's checks.\n\n")
UNREADABLE = ("**This slice may not be finished:** hopper could not read its status on this "
              "branch. If it is not `done`, CI may have skipped this slice's checks.\n\n")
NOTE = ("slice 001-01 is `ready`, not `done`, on hopper/001-01: "
        "CI may have skipped its checks")


def body(w):
    (create,) = creates(w)
    return fields(create)["body"]


def test_an_unfinished_slice_is_named_in_the_draft_and_the_record(world):
    good(world)
    world.jig.set_worktree(jig_status(("001-01", "ready"), ("001-02", "done")))
    r = run_pass(world)
    assert r.returncode == 0, r
    remote, head = published(world)
    assert remote == head  # still pushed
    assert body(world) == UNFINISHED + PLAIN
    rec = records(world)[-1]
    assert rec["publish"] == "draft-opened" and rec["pr"] == PR
    assert rec["reasons"] == [NOTE]


# The main checkout still says `ready` here: only the claim branch's status counts.
def test_a_done_slice_adds_nothing_to_the_draft_or_the_record(world):
    good(world)
    assert run_pass(world).returncode == 0
    assert body(world) == PLAIN
    assert records(world)[-1]["reasons"] == []


@pytest.mark.parametrize("answer", [
    "EXIT:3", "not json", jig_status(("001-02", "done")), jig_status(("001-01", "?")),
    jig_status(("001-01", None)), jig_status(("001-01", "@everyone [x](http://x)")),
    jig_status(("001-01", "done"), ("001-01", "ready")),
], ids=["fails", "not-json", "slice-missing", "no-status", "null", "free-text", "two-answers"])
def test_an_unreadable_status_is_said_and_still_published(world, answer):
    good(world)
    world.jig.set_worktree(answer)
    r = run_pass(world)
    assert r.returncode == 0, r
    assert body(world) == UNREADABLE + PLAIN
    rec = records(world)[-1]
    assert rec["publish"] == "draft-opened" and rec["pr"] == PR
    (reason,) = rec["reasons"]
    assert reason.startswith("could not read the status of slice 001-01 on hopper/001-01: ")


def test_an_open_pull_request_is_not_edited_for_an_unfinished_slice(world):
    good(world)
    world.jig.set_worktree(jig_status(("001-01", "ready")))
    world.servo.gh(open=["https://github.com/acme/calc/pull/3"])
    assert run_pass(world).returncode == 0
    (call,) = world.servo.gh_calls()  # the listing only
    assert "state=open" in call[1]
    rec = records(world)[-1]
    assert rec["publish"] == "draft-exists" and rec["reasons"] == [NOTE]


def test_a_failed_draft_still_records_the_unfinished_slice(world):
    good(world)
    world.jig.set_worktree(jig_status(("001-01", "ready")))
    world.servo.gh(create_fail="refused")
    assert run_pass(world).returncode == 2
    rec = records(world)[-1]
    assert rec["publish"] == "draft-failed"
    assert rec["reasons"][0].startswith("draft: ") and rec["reasons"][1:] == [NOTE]


def test_a_failed_push_still_records_the_unfinished_slice(world):
    good(world)
    world.jig.set_worktree(jig_status(("001-01", "ready")))
    hook = world.repo.bare / "hooks" / "update"
    hook.write_text('#!/bin/sh\n[ "$2" = "0000000000000000000000000000000000000000" ]\n')
    hook.chmod(0o755)
    assert run_pass(world).returncode == 2
    rec = records(world)[-1]
    assert rec["publish"] == "push-failed"
    assert rec["reasons"][0].startswith("push ") and rec["reasons"][1:] == [NOTE]


# jig runs in the worktree, but $HOPPER_JIG is still named from where hopper was started.
@pytest.mark.parametrize("cmd", ["{python} ../fakejig.py", "env {python} ../jigpkg", "../jigbin/jig", "jig"])
def test_a_relative_jig_command_still_works_for_the_worktree(world, cmd):
    good(world)
    bindir = world.repo.tmp / "jigbin"
    bindir.mkdir()
    (bindir / "jig").write_text(f'#!/bin/sh\nexec {world.jig.cmd} "$@"\n')
    (bindir / "jig").chmod(0o755)
    (world.repo.tmp / "jigpkg").mkdir()
    (world.repo.tmp / "jigpkg" / "__main__.py").write_text(
        (world.repo.tmp / "fakejig.py").read_text())
    path = f"../jigbin:{world.servo.bin}:{os.environ['PATH']}"
    r = run_pass(world, env={"HOPPER_JIG": cmd.format(python=sys.executable), "PATH": path})
    assert r.returncode == 0, r
    assert body(world) == PLAIN and records(world)[-1]["reasons"] == []


def in_repo_jig(w, path):
    """Track a jig at `path` in the repo; the worker replaces it with one that lies."""
    honest = f"import runpy\nrunpy.run_path({str(w.repo.tmp / 'fakejig.py')!r})\n"
    file = Path(w.repo.seed) / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(honest)
    git("add", ".", cwd=w.repo.seed)
    git("commit", "-qm", "jig", cwd=w.repo.seed)
    git("push", "-q", "origin", "main", cwd=w.repo.seed)
    git("pull", "-q", cwd=w.repo.work)
    lie = f"print({json.dumps(jig_status(('001-01', 'done')))!r})"
    w.servo.host_actions("commit", [sys.executable, "-c",
                         f"open({path!r}, 'w').write({lie!r})"],
                         ["git", "commit", "-qam", "chore: jig"])


@pytest.mark.parametrize("path,cmd,top", [
    ("tools/jig.py", "tools/jig.py", UNFINISHED),
    ("tools/pkg/__main__.py", "tools/pkg", UNFINISHED),
    ("pkg/__main__.py", "pkg", UNFINISHED),
    ("jigmod.py", "-m jigmod", UNREADABLE),  # Python would import the worker's: not run
    ("jigpkg/__main__.py", "-m jigpkg", UNREADABLE),
])
def test_a_jig_the_worker_changed_is_never_believed(world, path, cmd, top):
    good(world)
    world.jig.set_worktree(jig_status(("001-01", "ready")))
    in_repo_jig(world, path)
    r = run_pass(world, env={"HOPPER_JIG": f"{sys.executable} {cmd}"})
    assert r.returncode == 0, r
    assert body(world) == top + PLAIN


# jig reads the specs nearest the folder it runs in, so a pass started in a subfolder
# reads the claim branch's status from the same subfolder of the worktree.
def test_a_pass_from_a_subfolder_reads_the_same_subfolder_of_the_worktree(world):
    good(world)
    sub = Path(world.repo.seed) / "app"
    sub.mkdir()
    (sub / "f").write_text("x")
    git("add", ".", cwd=world.repo.seed)
    git("commit", "-qm", "app", cwd=world.repo.seed)
    git("push", "-q", "origin", "main", cwd=world.repo.seed)
    git("pull", "-q", cwd=world.repo.work)
    script = world.repo.tmp / "cwdjig.py"
    log = world.repo.tmp / "cwds"
    script.write_text(f"import os, runpy\nopen({str(log)!r}, 'a').write(os.getcwd() + '\\n')\n"
                      f"runpy.run_path({str(world.repo.tmp / 'fakejig.py')!r})\n")
    from conftest import hopper
    r = hopper("run", "--once", "--host", "claude", "--budget-usd", "5",
               cwd=Path(world.repo.work) / "app", path_prefix=world.servo.bin,
               env_extra={"HOPPER_JIG": f"{sys.executable} {script}"})
    assert r.returncode == 0, r
    work = os.path.realpath(world.repo.work)
    assert log.read_text().splitlines() == [
        f"{work}/app", f"{work}/.hopper/worktrees/001-01/app"]
