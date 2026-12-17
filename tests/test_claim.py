"""Slice 001-02: hopper claim <NNN-MM>."""

import shutil
import time

import pytest

from conftest import commit, git, hopper, remote_ref, remote_refs, start_hopper


# AC 5: an id that isn't NNN-MM exits 2 and pushes nothing.
@pytest.mark.parametrize("bad", ["1-2", "001-2", "0001-02", "001_02", "abc-de", "001-02x",
                                 "x001-02", "001-02\n", "../01-02", ""])
def test_bad_id_exits_2_and_pushes_nothing(repo, bad):
    before = remote_refs(repo.bare)
    r = hopper("claim", "--", bad, cwd=repo.work)
    assert r.returncode == 2, r
    assert "NNN-MM" in r.stderr
    assert remote_refs(repo.bare) == before


# AC 1: no claim branch -> create hopper/<NNN-MM> at the remote default branch's tip,
# print the branch name, exit 0.
def test_claim_creates_branch_at_default_tip(repo):
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 0, r
    assert r.stdout.strip() == "hopper/001-02"
    assert remote_ref(repo.bare, "refs/heads/hopper/001-02") == repo.tip()


def test_claim_uses_the_remote_tip_not_the_local_one(repo):
    # The default branch moved on after `work` was cloned, and `work` has local commits
    # of its own: the claim still lands on the remote's current tip.
    commit(repo.seed, "b")
    git("push", "-q", "origin", "main", cwd=repo.seed)
    commit(repo.work, "local-only")
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 0, r
    assert remote_ref(repo.bare, "refs/heads/hopper/001-02") == repo.tip()
    assert repo.tip() != git("rev-parse", "HEAD", cwd=repo.work)


def test_claim_follows_the_remote_default_branch_name(repo):
    # Default branch `trunk`, with a different `main` beside it.
    git("checkout", "-q", "-b", "trunk", cwd=repo.seed)
    trunk = commit(repo.seed, "t")
    git("push", "-q", "origin", "trunk", cwd=repo.seed)
    git("symbolic-ref", "HEAD", "refs/heads/trunk", cwd=repo.bare)
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 0, r
    assert remote_ref(repo.bare, "refs/heads/hopper/001-02") == trunk


# AC 2: the branch already exists -> exit 1 with CLAIMED, remote branch unchanged.
def test_existing_claim_at_the_same_tip_is_claimed(repo):
    # The common case: an earlier claim made at the same default-branch tip. git reports
    # that push as "up to date" with exit 0, so hopper must not read it as a win.
    git("push", "-q", "origin", "main:refs/heads/hopper/001-02", cwd=repo.seed)
    before = remote_refs(repo.bare)
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 1, r
    assert "CLAIMED" in r.stdout
    assert remote_refs(repo.bare) == before


def test_existing_claim_elsewhere_is_claimed_and_unchanged(repo):
    # The claim branch has moved on with a worker's commits.
    git("checkout", "-q", "-b", "hopper/001-02", cwd=repo.seed)
    commit(repo.seed, "work")
    git("push", "-q", "origin", "hopper/001-02", cwd=repo.seed)
    before = remote_refs(repo.bare)
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 1, r
    assert "CLAIMED" in r.stdout
    assert remote_refs(repo.bare) == before


def test_existing_claim_behind_the_tip_is_claimed_and_unchanged(repo):
    # Claimed at an older tip; the default branch has moved on since. A fast-forward
    # would be allowed without the lease, so this checks the lease is applied.
    git("push", "-q", "origin", "main:refs/heads/hopper/001-02", cwd=repo.seed)
    commit(repo.seed, "b")
    git("push", "-q", "origin", "main", cwd=repo.seed)
    before = remote_refs(repo.bare)
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 1, r
    assert "CLAIMED" in r.stdout
    assert remote_refs(repo.bare) == before


def test_rejected_push_without_a_claim_branch_is_not_claimed(repo):
    # The remote refuses the push for another reason (here a hook): no branch exists,
    # so this is an error (exit 2), not CLAIMED.
    hook = repo.bare / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho 'no hopper branches here' >&2\nexit 1\n")
    hook.chmod(0o755)
    r = hopper("claim", "001-02", cwd=repo.work)
    assert r.returncode == 2, r
    assert "CLAIMED" not in r.stdout
    assert "no claim" in r.stderr
    assert remote_ref(repo.bare, "refs/heads/hopper/001-02") is None


# AC 3: two claims for the same slice at the same time against one remote: exactly one
# exits 0. Two separate clones, racing at the same default-branch tip, several rounds.
# A small stagger in some rounds lets the second push see the first claim already
# made at the same SHA (git's "up to date"), as well as the true collision.
def test_concurrent_claims_have_exactly_one_winner(repo):
    other = repo.tmp / "other"
    git("clone", "-q", str(repo.bare), str(other), cwd=repo.tmp)
    for i in range(1, 13):
        if i % 2:  # half the rounds, neither clone has the new tip yet
            commit(repo.seed, f"round{i}")
            git("push", "-q", "origin", "main", cwd=repo.seed)
        slice_id = f"001-{i:02d}"
        procs = []
        for clone in (repo.work, other):
            procs.append(start_hopper("claim", slice_id, cwd=clone))
            time.sleep((0, 0.05, 0.15, 0.3)[i % 4])
        results = [(p.wait(timeout=60), *p.communicate()) for p in procs]
        codes = sorted(code for code, _, _ in results)
        assert codes == [0, 1], (slice_id, results)
        loser = next(out for code, out, _ in results if code == 1)
        assert "CLAIMED" in loser
        assert remote_ref(repo.bare, f"refs/heads/hopper/{slice_id}") == repo.tip()


# AC 4: the push is create-only (--force-with-lease=<ref>: with an empty expected value);
# hopper never uses a plain --force. A git wrapper on PATH records each push's argv.
def logging_git(tmp):
    real = shutil.which("git")
    bindir = tmp / "bin"
    bindir.mkdir()
    log = tmp / "git.log"
    shim = bindir / "git"
    shim.write_text(f"#!/bin/sh\nprintf '%s\\0' \"$@\" >> '{log}'\nprintf '\\n' >> '{log}'\n"
                    f"exec '{real}' \"$@\"\n")
    shim.chmod(0o755)
    return bindir, log


def pushes(log):
    calls = [line.rstrip("\0").split("\0") for line in log.read_text().splitlines() if line]
    return [c for c in calls if "push" in c]


@pytest.mark.parametrize("claimed_before", [False, True])
def test_push_is_create_only(repo, claimed_before):
    if claimed_before:
        git("push", "-q", "origin", "main:refs/heads/hopper/001-02", cwd=repo.seed)
    bindir, log = logging_git(repo.tmp)
    r = hopper("claim", "001-02", cwd=repo.work, path_prefix=bindir)
    assert r.returncode == (1 if claimed_before else 0), r
    calls = pushes(log)
    assert len(calls) == 1, calls
    push = calls[0]
    assert "--force-with-lease=refs/heads/hopper/001-02:" in push
    assert not any(a in ("--force", "-f", "--mirror", "--all") or a.startswith("--force-if")
                   or (a.startswith("-") and not a.startswith("--") and "f" in a)
                   for a in push), push
    refspecs = [a for a in push if ":" in a and not a.startswith("-")]
    assert refspecs == [f"{repo.tip()}:refs/heads/hopper/001-02"], push


# AC 6: the remote can't be reached -> exit 2, and no claim is reported.
@pytest.mark.parametrize("url", ["missing.git", "nosuchremote"])
def test_unreachable_remote_exits_2_without_a_claim(repo, url):
    if url == "missing.git":
        git("remote", "set-url", "origin", str(repo.tmp / url), cwd=repo.work)
        remote = "origin"
    else:
        remote = url
    r = hopper("claim", "001-02", "--remote", remote, cwd=repo.work)
    assert r.returncode == 2, r
    assert r.stdout == ""
    assert "no claim" in r.stderr
    assert remote_ref(repo.bare, "refs/heads/hopper/001-02") is None


def test_remote_lost_before_the_push_exits_2_without_a_claim(repo):
    # ls-remote and fetch work, then the remote is gone by the time of the push.
    bindir, _ = logging_git(repo.tmp)
    shim = bindir / "git"
    shim.write_text(shim.read_text().replace(
        "exec ", f"case \"$1\" in push) mv '{repo.bare}' '{repo.bare}.gone';; esac\nexec "))
    r = hopper("claim", "001-02", cwd=repo.work, path_prefix=bindir)
    assert r.returncode == 2, r
    assert r.stdout == ""
    assert "no claim" in r.stderr
