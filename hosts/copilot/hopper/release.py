"""hopper release: delete one claim branch that holds nothing (slice 003-02).

A claim is released only when `hopper claims` would call it `empty`: no open pull
request from its branch and no commits the default branch lacks. The delete is leased
on the commit that was checked, so a claim that moves meanwhile is left alone. Only the
remote branch goes; this clone's worktree and local branch stay.
"""

import sys

from hopper import claim
from hopper.claims import PREFIX, describe, state
from hopper.next import NextError


def refuse(message):
    print(f"hopper: {message}", file=sys.stderr)
    return 1


def release(slice_id, remote):
    ref = PREFIX + slice_id
    branch = f"hopper/{slice_id}"
    found = [line.split("\t")[0] for line in claim.git("ls-remote", remote, ref).splitlines()
             if line.split("\t")[-1] == ref]
    if not found:
        return refuse(f"no claim {branch}")
    sha = found[0]
    tip = claim.default_tip(remote)
    claim.git("fetch", "--quiet", "--no-write-fetch-head", remote, tip, sha)
    kind, detail = state(remote, slice_id, sha, tip)
    if kind != "empty":
        return refuse(f"not releasing {branch}: {describe(kind, detail)}")
    r = claim.run("push", "--porcelain", f"--force-with-lease={ref}:{sha}", remote, f":{ref}")
    result = claim.push_result(r, ref)
    if result is None:
        raise claim.GitError(claim.last_line(r))
    flag, summary = result
    if flag == "-" and r.returncode == 0:
        print(f"released {branch}")
        return 0
    if flag == "!":
        # A failed lease means the ref changed; anything else (a hook, branch
        # protection) is the remote refusing, which is a failure, not a move.
        now = [line.split("\t")[0] for line in claim.git("ls-remote", remote, ref).splitlines()
               if line.split("\t")[-1] == ref]
        if now != [sha]:
            return refuse(f"not releasing {branch}: it moved since it was checked")
    raise claim.GitError(f"push {flag!r} {summary}")


def main(slice_id, remote):
    if not claim.SLICE_ID.fullmatch(slice_id):
        return claim.fail(f"slice id must look like NNN-MM, got {slice_id!r}")
    try:
        return release(slice_id, remote)
    except claim.GitError as e:
        return claim.fail(f"cannot release hopper/{slice_id} on {remote}: {e}")
    except NextError as e:
        return claim.fail(f"cannot release hopper/{slice_id}: {e}")
