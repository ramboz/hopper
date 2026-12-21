"""hopper run --once: one dispatch pass, then exit.

Take ready, unclaimed slices in jig's order and ask servo's `ready.py launch` for each
until one gives a launch command; claim that slice, run the command as-is in a new
worktree on the claim branch, publish a passed run as a draft pull request (001-04),
and record the pass in `.hopper/passes.jsonl` (a `started` line, then its end). A person
runs `ready.py check` and `approve` beforehand; hopper never does (ADR-0001).
"""

import json
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from hopper import claim, versions
from hopper.publish import publish
from hopper.next import NextError, eligible, env_command

HOSTS = ("claude", "copilot", "codex")
DEFAULT_SERVO = "ready.py"
RUN_ID = "PEGBOARD_RUN_ID="
# What a worker gets of the caller's environment: enough to run programs, reach the user's
# git setup and credential helpers, and agree with `ready.py launch` on servo's ledger and
# time limits.
WORKER_ENV = ("HOME", "USER", "LOGNAME", "PATH", "SHELL", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR",
              "SSH_AUTH_SOCK", "XDG_CONFIG_HOME", "GH_CONFIG_DIR", "DBUS_SESSION_BUS_ADDRESS",
              "SERVO_LEDGER", "SERVO_GATE_TIMEOUT", "SERVO_CHECK_TIMEOUT")
# Where each host keeps its sign-in. No token: the owner names one in $HOPPER_PASS_ENV.
HOST_ENV = {"claude": ("CLAUDE_CONFIG_DIR",),
            "copilot": ("COPILOT_HOME", "COPILOT_GH_HOST", "GH_HOST")}


def worker_env(host):
    """The named variables a worker may see, plus those the owner lists in $HOPPER_PASS_ENV.
    What servo sets in its own `env` prefix comes on top."""
    extra = os.environ.get("HOPPER_PASS_ENV", "").replace(",", " ").split()
    # Neither message repeats a word: the value of a token may be there instead of its name.
    if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) for name in extra):
        raise NextError("$HOPPER_PASS_ENV must list variable names only, such as GH_TOKEN")
    unset = [str(i) for i, name in enumerate(extra, 1) if name not in os.environ]
    if unset:
        say(f"$HOPPER_PASS_ENV: not set, so not passed: name {', '.join(unset)} of "
            f"{len(extra)}", err=True)
    names = (*WORKER_ENV, *HOST_ENV.get(host, ()), *extra)
    return {name: os.environ[name] for name in names if name in os.environ}


def servo(*args):
    cmd = env_command("HOPPER_SERVO", DEFAULT_SERVO)
    try:
        return subprocess.run([*cmd, *args], capture_output=True, text=True)
    except OSError as e:
        raise NextError(f"servo not found ({cmd[0]}): {e.strerror or e}") from None


def refusal(r):
    lines = [x for x in r.stderr.strip().splitlines() if x.strip()]
    return lines[-1] if lines else f"ready.py launch exited {r.returncode} with no command"


def run_id(argv):
    """The run id in servo's `env ... PEGBOARD_RUN_ID=<id>` prefix, or None."""
    if not argv or argv[0] != "env":
        return None
    for word in argv[1:]:
        if word.startswith(RUN_ID):
            return word[len(RUN_ID):]
        if "=" not in word:
            break
    return None


def release(root, host, rid, record):
    """Return servo's reservation for a run that will not start (AC 11)."""
    if rid is None:
        return
    unit = "--credits" if host == "copilot" else "--usd"
    r = servo("spend", "record", "--target", root, "--run", rid, unit, "0")
    if r.returncode != 0:
        record["reasons"].append(f"spend release failed: {refusal(r)}")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write(root, record):
    """Append one line, stamped with the time it is written (RUN-002 F6)."""
    path = Path(root) / ".hopper" / "passes.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps({**record, "at": now()}) + "\n")


def say(message, err=False):
    print(f"hopper: {message}", file=sys.stderr if err else sys.stdout)


def main(host, caps, remote):
    if host not in HOSTS:
        say(f"--host must be one of {', '.join(HOSTS)}", err=True)
        return 2
    try:
        env = worker_env(host)
        root = claim.git("rev-parse", "--show-toplevel").strip()
        slices = eligible(remote)
    except (claim.GitError, NextError) as e:
        say(str(e), err=True)
        return 2
    record = {"v": 1, "at": now(),
              "slice": None, "host": host, "outcome": "nothing-ready", "reasons": [],
              "branch": None, "run_id": None, "command": None, "exit": None,
              "publish": None, "pr": None}
    code, command = 0, None
    if slices and host != "codex":  # servo refuses Codex anyway (AC 9)
        refusals, warnings, compared = versions.compare(host, root, remote, env)
        if refusals:  # the worker would follow other rules than CI checks with (001-05)
            record.update(outcome="launch-refused", reasons=refusals)
            write(root, record)
            for reason in refusals:
                say(reason, err=True)
            return 2
        record["reasons"].extend(warnings)
        for warning in warnings:
            say(warning, err=True)
        if not compared and not warnings:
            say("versions not compared: the repo pins no jig or servo plugin", err=True)
    try:
        for slice_id, _ in slices:
            r = servo("launch", "--target", root, "--goal", slice_id, "--host", host, *caps)
            # The whole of stdout is the command: servo quotes the slice text into the
            # prompt, so it spans several lines.
            if r.returncode == 0 and r.stdout.strip():
                command = r.stdout.strip()
                break
            why = refusal(r)
            record["outcome"] = "launch-refused"
            record["reasons"].append(f"{slice_id}: {why}")
            if "(codex_refused)" in why:  # recurs for every slice: stop (AC 9)
                print(why, file=sys.stderr)
                record["slice"] = slice_id
                code = 2
                break
    except NextError as e:
        say(str(e), err=True)
        record["reasons"].append(str(e))
        code = 2
    if command is None:
        write(root, record)
        for reason in record["reasons"]:
            say(reason, err=True)
        say(record["outcome"])
        return code
    branch = f"hopper/{slice_id}"
    record["slice"] = slice_id
    try:
        argv = shlex.split(command)
    except ValueError as e:  # servo reserved spend for it: give it back (AC 11)
        rid = next((w[len(RUN_ID):] for w in command.split() if w.startswith(RUN_ID)), None)
        record.update(outcome="launch-failed", run_id=rid,
                      reasons=[f"cannot parse servo's launch command: {e}", *record["reasons"]])
        release(root, host, rid, record)
        write(root, record)
        say(f"launch-failed: {slice_id}: cannot parse servo's launch command: {e}", err=True)
        return 2
    rid = run_id(argv)
    record["run_id"] = rid
    won, detail = claim.take(slice_id, remote)
    if won != claim.WON:
        release(root, host, rid, record)
        if won == claim.CLAIMED:
            record["outcome"] = "claimed-elsewhere"
        else:
            record.update(outcome="claim-failed", reasons=[detail, *record["reasons"]])
            code = 2
        write(root, record)
        say(f"{record['outcome']}: {slice_id}", err=code != 0)
        return code
    worktree = Path(root) / ".hopper" / "worktrees" / slice_id
    try:
        claim.git("worktree", "add", "--quiet", "-b", branch, str(worktree), detail)
    except claim.GitError as e:
        release(root, host, rid, record)
        record.update(outcome="launch-failed", branch=branch,
                      reasons=[f"worktree: {e}", *record["reasons"]])
        write(root, record)
        say(f"launch-failed: {slice_id}: {e}", err=True)
        return 2
    record.update(branch=branch, command=command)
    write(root, {**record, "outcome": "started"})  # a killed pass leaves this (AC 13)
    try:
        record["exit"] = subprocess.run(argv, cwd=worktree, env=env).returncode
        record["outcome"] = "launched"
    except OSError as e:
        release(root, host, rid, record)
        record.update(outcome="launch-failed", command=None,
                      reasons=[f"{argv[0]}: {e.strerror or e}", *record["reasons"]])
        write(root, record)
        say(f"launch-failed: {slice_id}: {e.strerror or e}", err=True)
        return 2
    done, pr, why, code = publish(servo, root, remote, worktree, slice_id, branch, detail,
                                  rid, record["exit"])
    record.update(publish=done, pr=pr, reasons=[*why, *record["reasons"]])
    write(root, record)
    say(f"launched {slice_id} on {branch} (run {rid}), exit {record['exit']}: {done}"
        + (f" {pr}" if pr else ""))
    for reason in why if code else []:
        say(reason, err=True)
    return code
