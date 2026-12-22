"""hopper claims: list the remote's claim branches and what each holds (slice 003-01).

A claim is `empty` when its commit is in the default branch's history (no work beyond
what it was claimed at), `work` when it has commits the default branch lacks, and `pr`
when an open pull request comes from its branch. Read-only: objects may be fetched, but
no local ref changes.
"""

import sys

from hopper import claim
from hopper.next import NextError, jig_status
from hopper.publish import open_prs

PREFIX = "refs/heads/hopper/"


def remote_claims(remote):
    """{slice id: commit} for every hopper/<NNN-MM> branch on the remote."""
    out = claim.git("ls-remote", remote, PREFIX + "*")
    found = {}
    for line in out.splitlines():
        sha, _, ref = line.partition("\t")
        sid = ref[len(PREFIX):] if ref.startswith(PREFIX) else ""
        if claim.SLICE_ID.fullmatch(sid):
            found[sid] = sha
    return found


def state(remote, slice_id, sha, tip):
    """('empty' | 'work' | 'pr', detail) for one claim; tip is the default branch's."""
    prs = open_prs(remote, f"hopper/{slice_id}", cwd=None)
    if prs:
        return "pr", prs[0]
    ahead = int(claim.git("rev-list", "--count", sha, f"^{tip}").strip())
    return ("work", ahead) if ahead else ("empty", None)


def survey(remote):
    """[(slice id, commit, state, detail)], sorted by slice id."""
    found = remote_claims(remote)
    if not found:
        return []
    tip = claim.default_tip(remote)
    # Objects only: the claim commits and the tip, so ancestry can be read locally.
    claim.git("fetch", "--quiet", "--no-write-fetch-head", remote, tip, *found.values())
    return [(sid, sha, *state(remote, sid, sha, tip)) for sid, sha in sorted(found.items())]


def describe(kind, detail):
    if kind == "work":
        return f"work ({detail} commit{'s' if detail != 1 else ''})"
    return f"pr {detail}" if kind == "pr" else "empty"


def main(remote):
    try:
        statuses = {sid: status for sid, _, status in jig_status()}
        rows = survey(remote)
    except claim.GitError as e:
        print(f"hopper: cannot read claims from {remote}: {e}", file=sys.stderr)
        return 2
    except NextError as e:
        print(f"hopper: {e}", file=sys.stderr)
        return 2
    if not rows:
        print("hopper: no claims")
        return 0
    for sid, sha, kind, detail in rows:
        status = statuses.get(sid)
        print(f"{sid}  {sha[:12]}  {describe(kind, detail)}  "
              + (f"slice {status}" if status else "unknown slice"))
    return 0
