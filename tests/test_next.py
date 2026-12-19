"""Slice 001-01: hopper next."""

import json
import sys
from pathlib import Path

import pytest

from conftest import git, hopper, remote_refs


def status(*slices):
    """`jig status --json` output (the v3.0.0-beta.12 shape) for (id, status) pairs."""
    return {"version": 1, "specs": [{
        "id": "001-x", "path": "docs/specs/001-x/spec.md", "status": "ready",
        "release": None,
        "slices": [{"id": i, "path": f"docs/specs/001-x/slice-{i}.md", "status": s,
                    "repos": None, "spec_trailer": False, "review": None}
                   for i, s in slices]}]}


@pytest.fixture
def jig(tmp_path):
    """A fake jig: `status --json` prints what set() wrote; anything else exits 9."""
    out = tmp_path / "jig-out"
    script = tmp_path / "fakejig.py"
    script.write_text(
        "import sys\n"
        f"OUT = {str(out)!r}\n"
        "if sys.argv[1:] != ['status', '--json']:\n"
        "    sys.exit(9)\n"
        "data = open(OUT).read()\n"
        "if data.startswith('EXIT:'):\n"
        "    sys.stderr.write('jig: broken\\n'); sys.exit(int(data[5:]))\n"
        "sys.stdout.write(data)\n")

    class Jig:
        cmd = f"{sys.executable} {script}"

        def set(self, data):
            out.write_text(data if isinstance(data, str) else json.dumps(data))

    return Jig()


def run_next(repo, jig, *args):
    return hopper("next", *args, cwd=repo.work, env_extra={"HOPPER_JIG": jig.cmd})


def claim_branch(repo, slice_id):
    git("push", "-q", "origin", f"main:refs/heads/hopper/{slice_id}", cwd=repo.seed)


# AC 1: one ready slice, no claim -> prints its id and path, exit 0.
def test_one_ready_slice_is_chosen(repo, jig):
    jig.set(status(("001-01", "ready")))
    r = run_next(repo, jig)
    assert r.returncode == 0, r
    assert r.stdout == "001-01 docs/specs/001-x/slice-001-01.md\n"


# AC 2: no ready slice -> `hopper: nothing ready`, exit 0.
@pytest.mark.parametrize("slices", [(), (("001-01", "draft"), ("001-02", "done"))])
def test_nothing_ready(repo, jig, slices):
    jig.set(status(*slices))
    r = run_next(repo, jig)
    assert r.returncode == 0, r
    assert r.stdout == "hopper: nothing ready\n"


# AC 3: draft and done are never chosen, wherever they sit in the order.
def test_draft_and_done_are_never_chosen(repo, jig):
    jig.set(status(("001-01", "draft"), ("001-02", "done"), ("001-03", "ready"),
                   ("001-04", "draft")))
    r = run_next(repo, jig)
    assert r.returncode == 0, r
    assert r.stdout.split()[0] == "001-03"


# AC 4: a claimed slice is skipped; --verbose lists it as claimed.
def test_claimed_slice_is_skipped(repo, jig):
    jig.set(status(("001-01", "ready"), ("001-02", "ready")))
    claim_branch(repo, "001-01")
    r = run_next(repo, jig)
    assert r.returncode == 0, r
    assert r.stdout.split()[0] == "001-02"
    assert "claimed" not in r.stdout + r.stderr
    v = run_next(repo, jig, "--verbose")
    assert v.stdout == r.stdout
    assert "001-01 claimed (hopper/001-01)" in v.stderr


def test_all_ready_slices_claimed_is_nothing_ready(repo, jig):
    jig.set(status(("001-01", "ready")))
    claim_branch(repo, "001-01")
    r = run_next(repo, jig, "--verbose")
    assert r.returncode == 0, r
    assert r.stdout == "hopper: nothing ready\n"
    assert "001-01 claimed" in r.stderr


def test_verbose_names_why_others_were_skipped(repo, jig):
    jig.set(status(("001-01", "draft"), ("001-02", "done"), ("001-03", "ready")))
    r = run_next(repo, jig, "--verbose")
    assert r.returncode == 0, r
    assert "001-01 draft" in r.stderr and "001-02 done" in r.stderr


def test_a_branch_named_like_a_claim_elsewhere_is_not_a_claim(repo, jig):
    jig.set(status(("001-01", "ready")))
    git("push", "-q", "origin", "main:refs/heads/x/hopper/001-01", cwd=repo.seed)
    r = run_next(repo, jig)
    assert r.stdout.split()[0] == "001-01"


# AC 5: the first eligible slice in jig's order, every time.
def test_first_in_jig_order_and_stable(repo, jig):
    jig.set(status(("002-03", "ready"), ("001-01", "ready"), ("001-02", "ready")))
    picks = {run_next(repo, jig).stdout for _ in range(3)}
    assert picks == {"002-03 docs/specs/001-x/slice-002-03.md\n"}


def test_order_follows_specs_then_slices(repo, jig):
    data = status(("001-01", "done"))
    later = status(("002-01", "ready"))["specs"][0]
    later["id"] = "002-y"
    data["specs"].append(later)
    jig.set(data)
    r = run_next(repo, jig)
    assert r.stdout.split()[0] == "002-01"


# AC 6: jig missing, failing, or unparseable -> exit 2 naming the cause, no choice.
@pytest.mark.parametrize("output,cause", [
    ("EXIT:3", "exited 3"),
    ("not json", "parse"),
    ('{"version": 1}', "parse"),
    ('{"version": 1, "specs": [{"slices": [{"id": "001-01"}]}]}', "parse"),
    ('[1, 2]', "parse"),
])
def test_jig_failures_exit_2(repo, jig, output, cause):
    jig.set(output)
    r = run_next(repo, jig)
    assert r.returncode == 2, r
    assert r.stdout == ""
    assert "jig" in r.stderr and cause in r.stderr


def test_jig_not_found_exits_2(repo, tmp_path):
    r = hopper("next", cwd=repo.work,
               env_extra={"HOPPER_JIG": str(tmp_path / "no-such-jig")})
    assert r.returncode == 2, r
    assert r.stdout == ""
    assert "not found" in r.stderr


def test_default_jig_command_is_jig_on_path(repo, tmp_path):
    empty = tmp_path / "emptybin"
    empty.mkdir()
    r = hopper("next", cwd=repo.work, env_extra={"PATH": str(empty)},
               keep_hopper_jig=False)
    assert r.returncode == 2, r
    assert "jig" in r.stderr and "not found" in r.stderr


def test_unreachable_remote_exits_2(repo, jig, tmp_path):
    jig.set(status(("001-01", "ready")))
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=repo.work)
    r = run_next(repo, jig)
    assert r.returncode == 2, r
    assert r.stdout == ""


# AC 7: it changes nothing locally or on the remote.
def test_next_changes_nothing(repo, jig):
    jig.set(status(("001-01", "ready"), ("001-02", "ready")))
    claim_branch(repo, "001-01")
    before_remote = remote_refs(repo.bare)
    before_local = git("for-each-ref", cwd=repo.work)
    before_files = sorted(str(p) for p in Path(repo.work).rglob("*"))
    before_status = git("status", "--porcelain", "--ignored", cwd=repo.work)
    for args in ((), ("--verbose",)):
        assert run_next(repo, jig, *args).returncode == 0
    assert remote_refs(repo.bare) == before_remote
    assert git("for-each-ref", cwd=repo.work) == before_local
    assert sorted(str(p) for p in Path(repo.work).rglob("*")) == before_files
    assert git("status", "--porcelain", "--ignored", cwd=repo.work) == before_status
