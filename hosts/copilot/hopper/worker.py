"""One worker in a clone of its own, and taking its commits over from there."""

import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from hopper import walls
from hopper.log import NotStarted, Stop, is_amount
from hopper.project import git, last_line, run


SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
PLUGINS = ("jig", "jig-lean")  # the older name is taken in every version
NEEDED = "jig, version 3 or later"


def _about(folder):
    """(name, version) from the plugin.json in `folder`, or None. A version that can't be read is None."""
    with suppress(OSError, ValueError, KeyError, TypeError, AttributeError):
        about = json.loads(Path(folder, ".claude-plugin/plugin.json").read_text())
        name, version = about["name"], str(about.get("version"))
        readable = isinstance(about.get("version"), str) and re.fullmatch(r"\d+\.\d+\.\d+([-+].*)?", version)
        return (name, version if readable else None) if name else None


def _major(version):
    return -1 if version is None else int(version.split(".")[0])


def _fits(about):
    name, version = about
    return name == "jig-lean" or name == "jig" and _major(version) >= 3


def _installed(names):
    """The folders of the installed plugins with these names, the one that was updated last first."""
    with suppress(OSError, ValueError, KeyError, TypeError, AttributeError):
        config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        plugins = json.loads((config / "plugins/installed_plugins.json").read_text())["plugins"]
        found = [x for name, entries in plugins.items() if name.split("@")[0] in names for x in entries]
        return [x["installPath"] for x in sorted(found, key=lambda x: x["lastUpdated"], reverse=True)]
    return []


def find_plugin():
    """The folder of jig: $HOPPER_JIG, or of the installed ones that can be taken the one that was updated last."""
    named = os.environ.get("HOPPER_JIG")
    found = [(folder, about) for folder in ([named] if named else _installed(PLUGINS)) if (about := _about(folder))]
    for folder, about in found:
        if _fits(about):
            return Path(folder).resolve()
    if not found:
        raise Stop(f"the plugin {NEEDED}, is not installed in Claude Code, and $HOPPER_JIG names no folder with it")
    name, version = found[0][1]
    raise Stop(f"the plugin that was found is {name}{f' {version}' if version else ''}, and hopper needs {NEEDED}")


def find_servo():
    """`bin/servo` of the installed plugin servo, version 1 or later, that was updated last, or None."""
    for folder in _installed(("servo",)):
        about, program = _about(folder), Path(folder, "bin/servo")
        if about and about[0] == "servo" and _major(about[1]) >= 1 and program.is_file() and os.access(program, os.X_OK):
            return str(program)
    return None


def remove(place):
    run("chmod", "-R", "u+rwx", str(place))  # the worker may have closed some
    shutil.rmtree(place, ignore_errors=True)
    for folder, names, files in os.walk(place):  # what is left, from above, as it may have locked some at each level
        for path in (os.path.join(folder, x) for x in (*names, *files)):
            with suppress(OSError):
                if hasattr(os, "lchflags"):
                    os.lchflags(path, 0)
                if not os.path.islink(path):
                    os.chmod(path, 0o700)
    shutil.rmtree(place, ignore_errors=True)
    if place.exists():
        print(f"hopper: could not remove {place}")


def _family(known):
    """`known` with all that came from it, and what of that still runs. A program may leave the group, or outlive its parent."""
    rows = (x.split(None, 4) for x in run("ps", "-axo", "pid=,ppid=,pgid=,stat=,lstart=").stdout.splitlines())
    table = {int(pid): (int(parent), int(group), state, born) for pid, parent, group, state, born in rows}
    # A number is used again after a while: then the time of birth differs.
    known = {pid: table[pid][3] if pid in table else born for pid, born in known.items()
             if pid not in table or born in (None, table[pid][3])}
    while new := {pid: row[3] for pid, row in table.items() if pid not in known and (row[0] in known or row[1] in known)}:
        known.update(new)
    return known, [pid for pid in known if pid in table and table[pid][2][0] != "Z"]


def stop(known, folder=None, patience=5):
    """Stop the processes in `known`, {pid: time of birth}, and all that came from them. Then what names `folder`, or works in it.
    All of it together gets `patience`, in seconds, to end by itself."""
    began = time.monotonic()
    while (family := _family(known))[1]:
        known, alive = family
        if time.monotonic() - began > patience + 10:
            raise Stop(f"can't stop what the worker started: {alive}")
        for pid in alive:
            with suppress(ProcessLookupError):
                os.kill(pid, signal.SIGTERM if time.monotonic() - began < patience else signal.SIGKILL)
        time.sleep(0.1)
    if folder:  # what cut all ties quickly is found by the folder
        found = re.findall(rf"^ *(\d+) .*{re.escape(str(folder))}\b", run("ps", "-axwwo", "pid=,command=").stdout, re.M)
        with suppress(Stop):
            texts = run("lsof", "-a", "-d", "cwd", "-u", str(os.getuid()), "-Fpfn").stdout
            found += re.findall(rf"^p(\d+)\nfcwd\nn{re.escape(str(folder))}(?:/.*)?$", texts, re.M)
        stop(dict.fromkeys(map(int, found)), None, max(0, patience + began - time.monotonic()))


def finish(helper):
    """Have a helper end what it started, which it knows best. `stop` before that would also stop what it needs for it."""
    helper.stdin.close()
    with suppress(subprocess.TimeoutExpired):
        helper.wait(3)


def supervise(argv, cwd, env, minutes, given="", folder=None, beside=None):
    """Run it, and then stop all that it started: also at the time limit, or when hopper itself is stopped.
    `beside` is a process that serves it, and ends with it.

    Returns the exit code, None if the time ran out, and what it printed: output and errors.
    """
    # The clock on the wall, as in the log: a computer that slept doesn't make a run longer.
    end, pause = time.time() + minutes * 60, 0.02
    with tempfile.TemporaryFile() as text, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        text.write(given.encode("utf-8", "replace"))
        text.seek(0)
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=text, stdout=out, stderr=err, start_new_session=True,
                                   close_fds=folder is not None)  # a review keeps the lock of its slice, a worker gets nothing
        known = {x.pid: None for x in (process, beside) if x}
        try:
            while process.poll() is None and time.time() < end:
                known, _ = _family(known)
                time.sleep(pause := min(1, pause * 1.5))
        finally:
            code = process.poll()
            before = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)  # Ctrl-C has to wait
            try:
                if beside:
                    finish(beside)
                stop(known, folder)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, before)
        return code, *(os.pread(file.fileno(), os.fstat(file.fileno()).st_size, 0).decode(errors="replace") for file in (out, err))


def make_clone(project, place, slice_id, base, start):
    """main at `base` with all its history, set up there, and then the slice's branch at `start`."""
    clone, temp, wanted, branch = place / "clone", place / "t", project.settings, f"refs/heads/hopper/{slice_id}"
    os.makedirs(temp / "home")
    os.makedirs(temp / "tmp")
    git("init", "-q", "--template=", "-b", project.branch, str(clone), closed=True)
    git("fetch", "-q", "--no-tags", "--no-write-fetch-head", "--update-head-ok", str(project.repo),
        f"{base}:refs/heads/{project.branch}", f"{start}:{branch}", cwd=clone, closed=True)
    git("reset", "-q", "--hard", cwd=clone, closed=True)
    if wanted["setup"]:
        config = (clone / ".git/config").read_bytes()
        env = walls.environment(temp, [walls.tool_folder(t) for t in wanted["tools"]])
        code, out, err = supervise(["/bin/sh", "-c", wanted["setup"]], clone, env, wanted["minutes"], folder=clone)
        if code != 0:
            raise NotStarted(f"`setup` in hopper.json failed: {'ran out of time' if code is None else last_line(err or out)}")
        (clone / ".git/config").write_bytes(config)  # tools like husky set hooks here
        shutil.rmtree(clone / ".git/hooks", ignore_errors=True)
    git("checkout", "-q", "-f", branch[11:], cwd=clone, closed=True)
    return clone, temp


def _events(out):
    events = []
    for line in out.split("\n"):
        with suppress(ValueError, RecursionError):
            events += [x for x in [json.loads(line)] if isinstance(x, dict) and x.get("type") in ("assistant", "result")]
    return events, events[-1] if events and events[-1]["type"] == "result" else {}


def last_message(out):
    """What the worker said at the end, or None."""
    said = _events(out)[1].get("result")
    return said if isinstance(said, str) else None


def outcome(code, out, err, cap):
    """What a worker cost, None if it didn't say, and why it failed, or None."""
    events, end = _events(out)
    cost = end.get("total_cost_usd") if is_amount(end.get("total_cost_usd")) else None
    said = last_line(str(end.get("result") or err))
    if code is None:
        return cost, "ran out of time"
    if (not events and code > 0) or (cost == 0 and end.get("is_error")):  # no login, no sandbox, no such model
        raise NotStarted(f"the worker did not start: {said}")
    if end.get("subtype") == "error_max_budget_usd":
        return cost, f"reached its cap of ${cap:.2f}"
    return cost, None if code == 0 and end.get("is_error") is False else f"the worker ended with an error: {said}"


def take_over(clone, copy, repo, branch):
    """Bring the worker's commits into `repo`, keep them there, and return the last one, or None if they can't be had.

    The worker must be dead, and git never runs in its clone. Only plain files with objects and the branch are copied into a new
    repository, none through a link, and the fetch from there checks every object.
    """
    git("init", "-q", "--bare", "--template=", str(copy), closed=True)
    run("chmod", "-R", "u+rwX", str(clone))  # it follows no links
    dot = clone / ".git"
    folders = [dot / "objects" / name for name in ("pack", *(f"{n:02x}" for n in range(256)))] + [(dot / "refs/heads" / branch).parent]
    paths = [dot / "packed-refs", *(path for folder in folders if folder.is_dir() for path in folder.iterdir())]
    for path in paths:
        if path.resolve() == path and path.is_file():
            target = copy / path.relative_to(dot)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    fetched = git("-c", "fetch.fsckObjects=true", "fetch", "-q", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
                  str(copy), f"+refs/heads/{branch}:refs/taken/{branch}", repo=repo, closed=True, check=False)
    return None if fetched.returncode else git("rev-parse", f"refs/taken/{branch}", repo=repo, closed=True).strip()
