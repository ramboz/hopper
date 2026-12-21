"""hopper next: report which slice a pass would take, and why, without changing anything."""

import json
import os
import shlex
import subprocess
import sys

from hopper.claim import GitError, git

DEFAULT_JIG = "jig"


class NextError(Exception):
    pass


def env_command(name, default):
    """The command in $name split into words; blank or unset means `default`."""
    value = os.environ.get(name, "")
    try:
        return shlex.split(value) or [default]
    except ValueError as e:
        raise NextError(f"cannot parse ${name} ({value!r}): {e}") from None


def jig_status():
    """Run `jig status --json` (the command comes from $HOPPER_JIG, default `jig`)."""
    cmd = env_command("HOPPER_JIG", DEFAULT_JIG)
    try:
        r = subprocess.run([*cmd, "status", "--json"], capture_output=True, text=True)
    except OSError as e:
        raise NextError(f"jig not found ({cmd[0]}): {e.strerror or e}") from None
    if r.returncode != 0:
        detail = r.stderr.strip().splitlines()
        raise NextError(f"jig status --json exited {r.returncode}"
                        + (f": {detail[-1]}" if detail else ""))
    try:
        data = json.loads(r.stdout)
        return [(s["id"], s["path"], s["status"])
                for spec in data["specs"] for s in spec["slices"]]
    except (ValueError, TypeError, KeyError) as e:
        raise NextError(f"cannot parse jig status --json output: {e!r}") from None


def claimed(remote):
    """Slice ids whose claim branch hopper/<id> exists on the remote."""
    prefix = "refs/heads/hopper/"
    try:
        out = git("ls-remote", remote, prefix + "*")
    except GitError as e:
        raise NextError(f"cannot read claims from {remote}: {e}") from None
    return {name[len(prefix):] for name in (line.split("\t")[-1] for line in out.splitlines())
            if name.startswith(prefix)}


def eligible(remote, log=None):
    """Every ready, unclaimed slice in jig's order, as (id, path) pairs."""
    slices = jig_status()
    taken = claimed(remote)
    found = []
    for slice_id, path, status in slices:
        if status != "ready":
            reason = status
        elif slice_id in taken:
            reason = f"claimed (hopper/{slice_id})"
        else:
            found.append((slice_id, path))
            continue
        if log:
            log(f"skipped {slice_id} {reason}")
    return found


def choose(remote, log=None):
    """The first ready, unclaimed slice in jig's order as (id, path), or None."""
    found = eligible(remote, log)
    return found[0] if found else None


def main(remote, verbose):
    log = (lambda line: print(f"hopper: {line}", file=sys.stderr)) if verbose else None
    try:
        chosen = choose(remote, log)
    except NextError as e:
        print(f"hopper: {e}", file=sys.stderr)
        return 2
    print(" ".join(chosen) if chosen else "hopper: nothing ready")
    return 0
