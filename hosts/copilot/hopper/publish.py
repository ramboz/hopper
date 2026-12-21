"""Publish a passed run as a draft pull request (slice 001-04, ADR-0003).

Only a run that exited 0, that servo recorded as `pass`, whose worktree is clean, on the
claim branch, with commits beyond the claim, and whose remote claim has not moved, is
pushed (a normal push) and opened as one draft. hopper never marks it ready, approves,
merges, or touches the default branch.
"""

import json
import subprocess

from hopper import claim
from hopper.next import NextError, env_command

DEFAULT_GH = "gh"


def gh(*args, cwd):
    cmd = env_command("HOPPER_GH", DEFAULT_GH)
    try:
        r = subprocess.run([*cmd, *args], cwd=cwd, capture_output=True, text=True)
    except OSError as e:
        raise NextError(f"gh not found ({cmd[0]}): {e.strerror or e}") from None
    if r.returncode != 0:
        lines = r.stderr.strip().splitlines()
        raise NextError(f"gh {args[0]} {args[1]} exited {r.returncode}"
                        + (f": {lines[-1]}" if lines else ""))
    return r.stdout.strip()


def servo_end(servo, root, rid):
    """servo's recorded end for this run id, or a reason it can't be read."""
    r = servo("spend", "status", "--target", root)
    if r.returncode != 0:
        return None, f"ready.py spend status exited {r.returncode}"
    try:
        runs = json.loads(r.stdout)["runs"]
        ends = [run.get("end") for run in runs if run.get("run_id") == rid]
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        return None, f"cannot parse ready.py spend status: {e!r}"
    return (ends[0], None) if ends else (None, f"no run {rid} in ready.py spend status")


def wt_git(worktree, *args):
    return claim.git("-C", str(worktree), *args).strip()


def publish(servo, root, remote, worktree, slice_id, branch, tip, rid, exit_code):
    """Returns (publish, pr, reasons, exit code) for the pass record (AC 10)."""
    if exit_code != 0:
        return "not-passed", None, [f"the run exited {exit_code}"], 0
    if rid is None:
        return "not-passed", None, ["servo's command carried no run id"], 0
    end, problem = servo_end(servo, root, rid)
    if end != "pass":
        return "not-passed", None, [problem or f"servo recorded end {end!r} for run {rid}"], 0
    try:
        if wt_git(worktree, "status", "--porcelain"):
            return "unclean", None, ["the worktree has uncommitted or untracked files"], 0
        head = claim.run("-C", str(worktree), "symbolic-ref", "--short", "-q", "HEAD")
        if head.stdout.strip() != branch:
            return "unclean", None, [f"the worktree's HEAD is not {branch}"], 0
        if wt_git(worktree, "rev-list", "--count", f"{tip}..HEAD") == "0":
            return "no-commits", None, [f"{branch} has no commit beyond the claim"], 0
        ref = f"refs/heads/{branch}"
        now = [line.split("\t")[0] for line in claim.git("ls-remote", remote, ref).splitlines()
               if line.split("\t")[-1] == ref]
        if now != [tip]:
            return "claim-moved", None, [f"{ref} on {remote} is no longer the claimed commit"], 0
        subject = wt_git(worktree, "log", "--reverse", "--format=%s", f"{tip}..HEAD")
        subject = subject.splitlines()[0]
        base = claim.default_branch(remote)
    except claim.GitError as e:  # servo passed it: a failure to publish, not a skip
        return "push-failed", None, [f"git: {e}"], 2
    push = claim.run("-C", str(worktree), "push", "--porcelain", remote, f"{branch}:{ref}")
    if push.returncode != 0:
        return "push-failed", None, [f"push {branch}: {claim.last_line(push)}"], 2
    try:
        existing = gh("pr", "list", "--head", branch, "--state", "open",
                      "--json", "url", "--jq", ".[].url", cwd=worktree).splitlines()
        if existing:
            return "draft-exists", existing[0], [], 0
        body = (f"Slice {slice_id}, servo run {rid}.\n\n"
                "Built unattended by hopper: servo recorded a pass for this run. "
                "No person has reviewed it yet.")
        out = gh("pr", "create", "--draft", "--head", branch, "--base", base,
                 "--title", subject, "--body", body, cwd=worktree)
    except NextError as e:
        return "draft-failed", None, [f"draft: {e}"], 2
    return "draft-opened", (out.splitlines() or [None])[-1], [], 0
