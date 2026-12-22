"""Slice 003-01: hopper claims."""

from pathlib import Path

from conftest import PR, commit, git, hopper, jig_status, remote_ref, remote_refs


def run_claims(repo, jig, servo, **extra):
    return hopper("claims", cwd=repo.work, path_prefix=servo.bin,
                  env_extra={"HOPPER_JIG": jig.cmd, **extra})


def lines(r):
    return {line.split()[0]: line for line in r.stdout.splitlines()}


# AC 1: one line per claim, sorted, with id, commit and state; none -> `no claims`.
def test_one_line_per_claim_sorted(claimed, jig, servo):
    r = run_claims(claimed, jig, servo)
    assert r.returncode == 0, r
    ids = [line.split()[0] for line in r.stdout.splitlines()]
    assert ids == ["001-01", "001-02", "001-03"]
    for sid, line in lines(r).items():
        sha = remote_ref(claimed.bare, f"refs/heads/hopper/{sid}")
        assert line.split()[1] == sha[:12], line


def test_no_claims(repo, jig, servo):
    jig.set(jig_status(("001-01", "ready")))
    r = run_claims(repo, jig, servo)
    assert r.returncode == 0, r
    assert r.stdout == "hopper: no claims\n"


# AC 2-4: empty, work (with the count), pr (with the URL, whatever the commits).
def test_states(claimed, jig, servo):
    got = lines(run_claims(claimed, jig, servo))
    assert got["001-01"].split()[2] == "empty"
    assert "work (2 commits)" in got["001-02"]
    assert f"pr {PR}" in got["001-03"] and "work" not in got["001-03"]


def test_a_claim_behind_the_default_branch_is_empty(claimed, jig, servo):
    commit(claimed.seed, "later")
    git("push", "-q", "origin", "main", cwd=claimed.seed)
    assert lines(run_claims(claimed, jig, servo))["001-01"].split()[2] == "empty"


def test_merged_work_is_empty(claimed, jig, servo):
    # The owner merges 001-02's work: main fast-forwards to the claim's commit.
    git("push", "-q", "origin", "w2:refs/heads/main", cwd=claimed.seed)
    assert lines(run_claims(claimed, jig, servo))["001-02"].split()[2] == "empty"


# AC 5: the slice's jig status, or `unknown slice`.
def test_slice_status_from_jig(claimed, jig, servo):
    jig.set(jig_status(("001-01", "ready"), ("001-02", "draft")))
    got = lines(run_claims(claimed, jig, servo))
    assert got["001-01"].endswith("slice ready")
    assert got["001-02"].endswith("slice draft")
    assert got["001-03"].endswith("unknown slice")


# AC 6: remote, jig or gh failure -> exit 2 naming the cause, no list.
def test_unreachable_remote(claimed, jig, servo, tmp_path):
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=claimed.work)
    r = run_claims(claimed, jig, servo)
    assert r.returncode == 2 and r.stdout == "" and "origin" in r.stderr, r


def test_jig_failure(claimed, jig, servo):
    jig.set("EXIT:3")
    r = run_claims(claimed, jig, servo)
    assert r.returncode == 2 and r.stdout == "" and "jig" in r.stderr, r


def test_gh_failure(claimed, jig, servo):
    servo.gh(list_fail=True)
    r = run_claims(claimed, jig, servo)
    assert r.returncode == 2 and r.stdout == "" and "gh" in r.stderr, r


def test_gh_missing(claimed, jig, servo, tmp_path):
    r = run_claims(claimed, jig, servo, HOPPER_GH=str(tmp_path / "no-gh"))
    assert r.returncode == 2 and r.stdout == "" and "gh" in r.stderr, r


# AC 7: nothing changes, locally or on the remote; no local refs fetched.
def test_claims_changes_nothing(claimed, jig, servo):
    before = (remote_refs(claimed.bare), git("for-each-ref", cwd=claimed.work),
              git("status", "--porcelain", "--ignored", cwd=claimed.work),
              sorted(str(p) for p in Path(claimed.work).rglob("*") if ".git" not in p.parts))
    assert run_claims(claimed, jig, servo).returncode == 0
    after = (remote_refs(claimed.bare), git("for-each-ref", cwd=claimed.work),
             git("status", "--porcelain", "--ignored", cwd=claimed.work),
             sorted(str(p) for p in Path(claimed.work).rglob("*") if ".git" not in p.parts))
    assert after == before
    assert not [c for c in servo.gh_calls() if "POST" in c or "PATCH" in c or "PUT" in c]


def test_only_slice_id_branches_are_claims(claimed, jig, servo):
    git("push", "-q", "origin", "main:refs/heads/hopper/notid", cwd=claimed.seed)
    got = lines(run_claims(claimed, jig, servo))
    assert sorted(got) == ["001-01", "001-02", "001-03"]
