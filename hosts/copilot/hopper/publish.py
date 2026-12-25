"""Publish a passed run as a draft pull request (slice 001-04, ADR-0003).

Only a run that exited 0, that servo recorded as `pass`, whose worktree is clean, on the
claim branch, with commits beyond the claim, and whose remote claim has not moved, is
pushed (a normal push) and opened as one draft, through GitHub's REST API. hopper never marks it ready, approves,
merges, or touches the default branch. When the slice is not `done` on the claim branch,
the draft and the pass record say so.
"""

import json
import re
import subprocess
from pathlib import Path

from hopper import claim
from hopper.next import NextError, env_command, jig_status

DEFAULT_GH = "gh"


def gh(*args, cwd):
    cmd = env_command("HOPPER_GH", DEFAULT_GH)
    try:
        r = subprocess.run([*cmd, *args], cwd=cwd, capture_output=True, text=True)
    except OSError as e:
        raise NextError(f"gh not found ({cmd[0]}): {e.strerror or e}") from None
    if r.returncode != 0:
        lines = r.stderr.strip().splitlines()
        raise NextError(f"gh {' '.join(a for a in args if not a.startswith('-'))[:80]} "
                        f"exited {r.returncode}" + (f": {lines[-1]}" if lines else ""))
    return r.stdout.strip()


def repo_slug(url):
    """`owner/repo` from a GitHub remote URL (https or ssh), or None."""
    m = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", url.strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def pulls_repo(remote):
    """(owner/repo, owner) for the REST pulls endpoint: from the remote's GitHub URL, or
    gh's {owner}/{repo} placeholders when gh can't be told."""
    url = claim.run("remote", "get-url", remote).stdout
    slug = repo_slug(url) or "{owner}/{repo}"
    return slug, slug.split("/")[0]


def open_prs(remote, branch, cwd):
    """URLs of the open pull requests from `branch`, through GitHub's REST API."""
    slug, owner = pulls_repo(remote)
    return gh("api", f"repos/{slug}/pulls?head={owner}:{branch}&state=open",
              "--jq", ".[].html_url", cwd=cwd).splitlines()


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


def slice_status(worktree, slice_id):
    """The slice's status in the claim worktree, from jig, or a reason it can't be read."""
    try:
        # jig reads the specs nearest its folder: use the one this pass was started in.
        folder = Path(worktree, claim.git("rev-parse", "--show-prefix").strip())
        found = [status for sid, _, status in jig_status(folder if folder.is_dir() else worktree)
                 if sid == slice_id]
    except (claim.GitError, NextError, ValueError) as e:  # ValueError: undecodable output
        return None, str(e)
    if len(found) != 1:
        return None, f"jig status --json lists it {len(found)} times"
    # A worker wrote it, and it goes into the draft: one plain word, or it isn't a status.
    if not isinstance(found[0], str) or not re.fullmatch(r"[a-z][a-z-]{0,30}", found[0]):
        return None, f"jig status --json gives the status {str(found[0])[:60]!r}"
    return found[0], None


def unfinished(worktree, slice_id, branch):
    """(text for the top of the draft's body, reasons for the pass record): both empty
    when the slice is `done` on the claim branch. The body gets no error detail, which
    could hold a local path."""
    status, problem = slice_status(worktree, slice_id)
    if status == "done":
        return "", []
    if status is None:
        return ("**This slice may not be finished:** hopper could not read its status on this "
                "branch. If it is not `done`, CI may have skipped this slice's checks.\n\n",
                [f"could not read the status of slice {slice_id} on {branch}: {problem}"])
    return (f"**This slice is not finished:** its status on this branch is `{status}`, not "
            "`done`. CI may have skipped this slice's checks.\n\n",
            [f"slice {slice_id} is `{status}`, not `done`, on {branch}: "
             "CI may have skipped its checks"])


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
    warning, note = unfinished(worktree, slice_id, branch)
    push = claim.run("-C", str(worktree), "push", "--porcelain", remote, f"{branch}:{ref}")
    if push.returncode != 0:
        return "push-failed", None, [f"push {branch}: {claim.last_line(push)}", *note], 2
    # REST, not `gh pr` (GraphQL), which some hosts refuse (RUN-002 F1). The repository is
    # the one pushed to; with a remote gh can't parse, its placeholders resolve it.
    slug, _ = pulls_repo(remote)
    try:
        existing = open_prs(remote, branch, cwd=worktree)
        if existing:
            return "draft-exists", existing[0], note, 0
        body = (f"{warning}Slice {slice_id}, servo run {rid}.\n\n"
                "Built unattended by hopper: servo recorded a pass for this run. "
                "No person has reviewed it yet.")
        out = gh("api", "-X", "POST", f"repos/{slug}/pulls", "-f", f"title={subject}",
                 "-f", f"head={branch}", "-f", f"base={base}", "-f", f"body={body}",
                 "-F", "draft=true", "--jq", ".html_url", cwd=worktree)
    except NextError as e:
        return "draft-failed", None, [f"draft: {e}", *note], 2
    return "draft-opened", (out.splitlines() or [None])[-1], note, 0
