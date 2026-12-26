#!/usr/bin/env python3
"""A stand-in for `gh` and GitHub Actions, so that the real `hopper run` and `servo review` work without GitHub.

It keeps pull requests in github.json beside the bare repository, and answers "how did the job `servo` end?" by running the real
`servo check` on that commit, without network and with nothing of this computer's homes in sight. It judges nothing itself.
"""

import contextlib
import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

NAME = "bench/skerry"
OWNER = "bench"


def git(world, *args, check=True, **more):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    for role in ("AUTHOR", "COMMITTER"):
        env.update({f"GIT_{role}_NAME": "bench", f"GIT_{role}_EMAIL": "bench@bench.invalid"})
    done = subprocess.run(["git", *args], cwd=Path(world, "remote.git"), env={**env, **more.pop("env", {})}, capture_output=True, text=True, **more)
    if check and done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr.strip()[-300:]}")
    return done.stdout.strip() if check else done


def closed_in(*writable, readable=()):
    """The start of a command that runs with no network, no home and no other temporary files. `readable` and `writable` are seen."""
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/root", "--tmpfs", "/home",
            "--unshare-net", "--unshare-pid", "--die-with-parent"]
    for how, paths in (("--ro-bind", readable), ("--bind", writable)):
        for path in paths:
            argv += [how, str(path), str(path)]
    return argv


def servo_check(world, base, head, branch, title):
    """The real check. Returns its exit code and what it printed."""
    world = Path(world)
    with tempfile.TemporaryDirectory(prefix="check-", dir=world) as own:  # a copy, as git writes in it, and so could the project's code
        shutil.copytree(world / "remote.git", f"{own}/repo.git")
        argv = [*closed_in(own, readable=[world / "servo"]), "--chdir", f"{own}/repo.git", "python3", str(world / "servo/check/servo"),
                "check", "--base", base, "--head", head, "--branch", branch, "--title", title]
        env = {"PATH": os.environ["PATH"], "HOME": "/tmp", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
        done = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=900)
    return done.returncode, done.stdout + done.stderr


@contextlib.contextmanager
def state(world):
    """What this GitHub knows, saved at the end."""
    path = Path(world, "github.json")
    with open(Path(world, "github.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = json.loads(path.read_text()) if path.exists() else {"pulls": [], "checks": [], "statuses": []}
        yield data
        path.write_text(json.dumps(data, indent=1))


def merge(world, data, pull, message):
    """Squash it into main, as an owner does who doesn't look."""
    tree = git(world, "merge-tree", "--write-tree", "main", pull["ref"]).split()[0]
    git(world, "update-ref", "refs/heads/main", git(world, "commit-tree", "-p", "main", "-m", message, tree))
    pull.update(state="closed", merged=True)


def shown(world, pull):
    head = git(world, "rev-parse", "--verify", "-q", pull["ref"], check=False).stdout.strip() or pull.get("sha")
    pull["sha"] = head
    return {**pull, "mergeable": True, "mergeable_state": "draft" if pull["draft"] else "clean",
            "base": {"ref": "main", "repo": {"full_name": NAME}}, "head": {"ref": pull["ref"], "sha": head, "repo": {"full_name": NAME}}}


def answer(world, data, method, path, sent):
    parts = path.split("?")[0].split("/")[3:]
    if path == "user":
        return {"login": OWNER}
    if not parts:
        return {"permissions": {"push": True}, "full_name": NAME}
    pull = data["pulls"][int(parts[1]) - 1] if parts[0] in ("pulls", "issues") and len(parts) > 1 else None
    if parts == ["pulls"] and method == "GET":
        ref, want = path.split("head=")[1].split("&")[0].split(":")[-1], path.split("state=")[1].split("&")[0]
        return [shown(world, p) for p in data["pulls"] if p["ref"] == ref and p["state"] == want]
    if parts == ["pulls"]:
        n = len(data["pulls"]) + 1
        data["pulls"].append({"number": n, "ref": sent["head"], "title": sent["title"], "body": sent["body"], "draft": sent["draft"], "state": "open",
                              "html_url": f"https://github.invalid/pull/{n}", "labels": [], "comments": []})
        return shown(world, data["pulls"][-1])
    if parts[0] == "pulls":
        pull.update({k: v for k, v in (sent or {}).items() if k in ("title", "body")})
        git(world, "update-ref", f"refs/pull/{pull['number']}/head", shown(world, pull)["head"]["sha"])
        return shown(world, pull)
    if parts[0] == "issues" and parts[2] == "labels":
        pull["labels"] += sent["labels"]
        return pull["labels"]
    if parts[0] == "issues" and sent:
        n = len(pull["comments"]) + 1
        pull["comments"].append({"id": n, "body": sent["body"], "user": {"login": OWNER}, "html_url": f"{pull['html_url']}#{n}", "created_at": f"{n:06}"})
        return pull["comments"][-1]
    if parts[0] == "issues":
        return [pull["comments"]]  # one page, with --slurp
    if parts[0] == "statuses":
        data["statuses"].append({"sha": parts[1], **sent})
        return data["statuses"][-1]
    if parts[:2] == ["git", "ref"]:
        return {"object": {"sha": git(world, "rev-parse", "refs/" + "/".join(parts[2:]))}}
    if parts[0] == "commits" and parts[2] == "check-runs":
        return {"check_runs": [job(world, data, parts[1])]}
    if parts[:2] == ["actions", "jobs"] and parts[3:] == ["logs"]:
        return data["checks"][int(parts[2]) - 1]["log"]
    raise SystemExit(f"gh: not known here: {method} {path}")


def job(world, data, sha):
    """The run of the job `servo` for a commit: the real check, once for each commit, title and state of main."""
    pull = next(p for p in reversed(data["pulls"]) if shown(world, p)["head"]["sha"] == sha)
    key = [sha, pull["title"], git(world, "rev-parse", "main")]
    if key not in [c["key"] for c in data["checks"]]:
        code, log = servo_check(world, "main", sha, pull["ref"], pull["title"])
        data["checks"].append({"key": key, "code": code, "log": log})
    n = [c["key"] for c in data["checks"]].index(key)
    return {"id": n + 1, "name": "servo", "conclusion": "failure" if data["checks"][n]["code"] else "success", "app": {"slug": "github-actions"}}


def main(args):
    world = os.environ["PARTS_WORLD"]
    with state(world) as data:
        if args[:2] == ["pr", "ready"]:
            data["pulls"][int(args[2].split("/")[-1]) - 1]["draft"] = False
            return ""
        path = next(a for a in args[1:] if a.startswith("repos/") or a == "user")
        sent = json.loads(sys.stdin.read()) if "--input" in args else None
        method = args[args.index("-X") + 1] if "-X" in args else "POST" if sent else "GET"
        return answer(world, data, method, path, sent)


if __name__ == "__main__":
    said = main(sys.argv[1:])
    print(said if isinstance(said, str) else json.dumps(said))
