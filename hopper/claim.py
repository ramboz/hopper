"""hopper claim: take a slice for one worker with a create-only branch push (ADR-0002)."""

import re
import subprocess
import sys

SLICE_ID = re.compile(r"[0-9]{3}-[0-9]{2}")


class GitError(Exception):
    pass


def run(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def last_line(r):
    lines = r.stderr.strip().splitlines()
    return lines[-1] if lines else f"git {r.args[1]} exited {r.returncode}"


def git(*args):
    """Run git in the current directory; return stdout, raise GitError on failure."""
    r = run(*args)
    if r.returncode != 0:
        raise GitError(last_line(r))
    return r.stdout


def fail(message):
    print(f"hopper: {message}", file=sys.stderr)
    return 2


def default_branch(remote):
    """The name of the remote's default branch, from its HEAD symref."""
    for line in git("ls-remote", "--symref", remote, "HEAD").splitlines():
        value, _, name = line.partition("\t")
        if name == "HEAD" and value.startswith("ref: refs/heads/"):
            return value[len("ref: refs/heads/"):]
    raise GitError(f"{remote} advertises no default branch (HEAD)")


def default_tip(remote):
    """The SHA at the tip of the remote's default branch."""
    head = None
    for line in git("ls-remote", "--symref", remote, "HEAD").splitlines():
        value, _, name = line.partition("\t")
        if name == "HEAD" and not value.startswith("ref: "):
            head = value
    if not head:
        raise GitError(f"{remote} advertises no default branch (HEAD)")
    return head


def remote_has(remote, ref):
    return any(line.split("\t")[-1] == ref
               for line in git("ls-remote", remote, ref).splitlines())


def push_result(r, ref):
    """The porcelain flag and summary git push printed for ref, or None."""
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[1].endswith(":" + ref):
            return parts[0], parts[2]
    return None


def fetch_tip(remote):
    """The remote default branch's tip, fetched by SHA without touching local refs."""
    tip = default_tip(remote)
    git("fetch", "--quiet", "--no-write-fetch-head", remote, tip)
    return tip


WON, CLAIMED, FAILED = 0, 1, 2


def take(slice_id, remote):
    """Claim hopper/<slice_id> at the remote default branch's tip.

    Returns (WON, tip), (CLAIMED, None) or (FAILED, reason)."""
    if not SLICE_ID.fullmatch(slice_id):
        return FAILED, f"slice id must look like NNN-MM, got {slice_id!r}"
    ref = f"refs/heads/hopper/{slice_id}"
    try:
        tip = fetch_tip(remote)  # the worker may not have it
        # Create-only: the empty expected value means the ref must not exist yet.
        r = run("push", "--porcelain", f"--force-with-lease={ref}:", remote, f"{tip}:{ref}")
        result = push_result(r, ref)
        if result is None:
            raise GitError(last_line(r))
        flag, summary = result
        if flag == "*" and r.returncode == 0:
            return WON, tip
        if flag == "=":
            # git skips the lease when the ref already holds this SHA, and reports
            # "up to date". That is someone's claim (perhaps our own, reply lost).
            return CLAIMED, None
        if flag == "!" and remote_has(remote, ref):
            return CLAIMED, None
        raise GitError(f"push {flag!r} {summary}")
    except GitError as e:
        return FAILED, f"no claim: {e}"


def main(slice_id, remote):
    code, detail = take(slice_id, remote)
    branch = f"hopper/{slice_id}"
    if code == WON:
        print(branch)
    elif code == CLAIMED:
        print(f"CLAIMED {branch}")
    else:
        return fail(detail)
    return code
