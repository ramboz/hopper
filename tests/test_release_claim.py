"""Slice 003-02: hopper release <NNN-MM>."""

import shutil
import subprocess
import sys

import pytest

from conftest import PR, commit, env, git, hopper, jig_status, remote_ref, remote_refs


def run_release(repo, jig, servo, slice_id, **extra):
    return hopper("release", slice_id, cwd=repo.work, path_prefix=servo.bin,
                  env_extra={"HOPPER_JIG": jig.cmd, **extra})


def heads(bare):
    return {line.split()[0] for line in remote_refs(bare).splitlines()}


# AC 1: an empty claim with no open PR is deleted.
def test_an_empty_claim_is_released(claimed, jig, servo):
    r = run_release(claimed, jig, servo, "001-01")
    assert r.returncode == 0, r
    assert r.stdout == "released hopper/001-01\n"
    assert remote_ref(claimed.bare, "refs/heads/hopper/001-01") is None


# AC 2: the delete is leased on the checked commit; never --force or a + refspec.
def test_the_delete_is_leased(claimed, jig, servo, tmp_path):
    real = shutil.which("git")
    bindir = tmp_path / "gitlog"
    bindir.mkdir()
    log = tmp_path / "git.log"
    (bindir / "git").write_text(f"#!/bin/sh\nprintf '%s\\0' \"$@\" >> '{log}'\n"
                                f"printf '\\n' >> '{log}'\nexec '{real}' \"$@\"\n")
    (bindir / "git").chmod(0o755)
    sha = remote_ref(claimed.bare, "refs/heads/hopper/001-01")
    e = {**env(servo.bin), "HOPPER_JIG": jig.cmd,
         "PATH": f"{bindir}:{servo.bin}:{env()['PATH']}"}
    r = subprocess.run([sys.executable, "-m", "hopper", "release", "001-01"],
                       cwd=claimed.work, env=e, capture_output=True, text=True)
    assert r.returncode == 0, r
    pushes = [c.rstrip("\0").split("\0") for c in (log.read_text() if log.exists() else "").splitlines()
              if c and "push" in c.split("\0")]
    assert len(pushes) == 1, pushes
    push = pushes[0]
    assert f"--force-with-lease=refs/heads/hopper/001-01:{sha}" in push, push
    assert not any(a in ("-f", "--force", "--mirror", "--all", "--prune") or a.startswith("+")
                   for a in push), push
    assert push[-1] == ":refs/heads/hopper/001-01", push


def test_a_claim_that_moves_meanwhile_is_not_deleted(claimed, jig, servo, tmp_path):
    # A git wrapper moves the claim between hopper's check and its push.
    real = shutil.which("git")
    bindir = tmp_path / "mover"
    bindir.mkdir()
    (bindir / "git").write_text(
        "#!/bin/sh\ncase \" $* \" in *\" push \"*)\n"
        f"  (cd '{claimed.seed}' && '{real}' commit -q --allow-empty -m moved && "
        f"'{real}' push -q -f origin HEAD:refs/heads/hopper/001-01) ;;\nesac\n"
        f"exec '{real}' \"$@\"\n")
    (bindir / "git").chmod(0o755)
    e = {**env(servo.bin), "HOPPER_JIG": jig.cmd,
         "PATH": f"{bindir}:{servo.bin}:{env()['PATH']}"}
    r = subprocess.run([sys.executable, "-m", "hopper", "release", "001-01"],
                       cwd=claimed.work, env=e, capture_output=True, text=True)
    assert r.returncode == 1, r
    assert remote_ref(claimed.bare, "refs/heads/hopper/001-01") is not None
    assert "released" not in r.stdout


# AC 3, 4: work or an open PR is refused with exit 1.
def test_a_claim_with_work_is_refused(claimed, jig, servo):
    before = remote_refs(claimed.bare)
    r = run_release(claimed, jig, servo, "001-02")
    assert r.returncode == 1, r
    assert "2 commits" in r.stdout + r.stderr
    assert remote_refs(claimed.bare) == before


def test_a_claim_with_an_open_pr_is_refused(claimed, jig, servo):
    before = remote_refs(claimed.bare)
    r = run_release(claimed, jig, servo, "001-03")
    assert r.returncode == 1, r
    assert PR in r.stdout + r.stderr
    assert remote_refs(claimed.bare) == before


def test_an_empty_claim_with_an_open_pr_is_refused(claimed, jig, servo):
    servo.gh(open_by_head={"hopper/001-01": [PR]})
    r = run_release(claimed, jig, servo, "001-01")
    assert r.returncode == 1, r
    assert remote_ref(claimed.bare, "refs/heads/hopper/001-01") is not None


# AC 5: no such claim.
def test_no_claim(claimed, jig, servo):
    r = run_release(claimed, jig, servo, "009-09")
    assert r.returncode == 1, r
    assert r.stderr.strip() == "hopper: no claim hopper/009-09"


# AC 6: bad id, unreachable remote, failing gh -> exit 2, nothing deleted.
@pytest.mark.parametrize("bad", ["1-2", "001_01", "../01-01", ""])
def test_a_bad_id_exits_2(claimed, jig, servo, bad):
    before = remote_refs(claimed.bare)
    r = run_release(claimed, jig, servo, bad)
    assert r.returncode == 2, r
    assert remote_refs(claimed.bare) == before


def test_an_unreachable_remote_exits_2(claimed, jig, servo, tmp_path):
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=claimed.work)
    r = run_release(claimed, jig, servo, "001-01")
    assert r.returncode == 2, r
    assert "origin" in r.stderr and "released" not in r.stdout


def test_a_failing_gh_deletes_nothing(claimed, jig, servo):
    servo.gh(list_fail=True)
    r = run_release(claimed, jig, servo, "001-01")
    assert r.returncode == 2, r
    assert remote_ref(claimed.bare, "refs/heads/hopper/001-01") is not None


# AC 7: only hopper/<NNN-MM> goes; the default branch and slice status are untouched.
def test_only_that_branch_is_removed(claimed, jig, servo):
    before = heads(claimed.bare)
    main = remote_ref(claimed.bare, "refs/heads/main")
    tracked = git("status", "--porcelain", "--untracked-files=no", cwd=claimed.work)
    assert run_release(claimed, jig, servo, "001-01").returncode == 0
    assert heads(claimed.bare) == before - {"refs/heads/hopper/001-01"}
    assert remote_ref(claimed.bare, "refs/heads/main") == main
    assert git("status", "--porcelain", "--untracked-files=no", cwd=claimed.work) == tracked


# AC 8: a released ready slice is offered again.
def test_next_offers_a_released_slice(claimed, jig, servo):
    jig.set(jig_status(("001-01", "ready")))
    before = hopper("next", cwd=claimed.work, env_extra={"HOPPER_JIG": jig.cmd})
    assert before.stdout == "hopper: nothing ready\n", before
    assert run_release(claimed, jig, servo, "001-01").returncode == 0
    after = hopper("next", cwd=claimed.work, env_extra={"HOPPER_JIG": jig.cmd})
    assert after.stdout.split()[0] == "001-01", after


# AC 9: this clone's worktree and local branch stay.
def test_the_local_worktree_stays(claimed, jig, servo):
    wt = claimed.work / ".hopper" / "worktrees" / "001-01"
    git("fetch", "-q", "origin", "hopper/001-01", cwd=claimed.work)
    git("worktree", "add", "-q", "-b", "hopper/001-01", str(wt), "FETCH_HEAD", cwd=claimed.work)
    commit(wt, "local-only")
    assert run_release(claimed, jig, servo, "001-01").returncode == 0
    assert wt.is_dir()
    assert git("rev-parse", "--abbrev-ref", "HEAD", cwd=wt) == "hopper/001-01"
    assert git("rev-parse", "--verify", "-q", "refs/heads/hopper/001-01", cwd=claimed.work)


def test_a_remote_rejection_is_a_failure_not_a_move(claimed, jig, servo):
    hook = claimed.bare / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    r = run_release(claimed, jig, servo, "001-01")
    assert r.returncode == 2, r
    assert "moved" not in r.stderr
    assert remote_ref(claimed.bare, "refs/heads/hopper/001-01") is not None
