"""hopper's log in the shared .git folder: what happened, and what it cost. It is also how a killed hopper's work goes on.

`what` is, in the order of a slice's way: `claim` (with `base`), or then `lost`; for each worker and review `start` (with `run`, `job`,
`cap`, `until`, and for a worker `place` and `model`) and `end`; `taken` (with `head`; with `beside`, what ran beside the worker; with `text`, the worker's last
message; with `near`, that it came near its limit; or with `base` if it is main that was merged in), and `failed` if it can't go on; `pr` or `stopped` (with `pr`, `pull`); `checked`;
`reviewed`; and at last `ready`, `merged`, `closed` or `stuck`. A line that is there again, with `rerun`, says that GitHub was asked to
run a commit's job once more: {commit: job}, with 0 for the job once hopper doesn't wait for a new one. `waits` says why it didn't go on. `ended` has no slice: it says why a whole
run did. What a line lacks is None.
"""

import fcntl
import json
import os
import time
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime
from types import SimpleNamespace


class Stop(Exception):
    """hopper can't go on. `code` is its exit code: 0 if that is as it should be."""
    code = 2


class Lost(Stop):
    """GitHub can't be reached. It may be back in a moment, and `drive` takes the step again."""


class Refused(Stop):
    """GitHub has answered, and didn't do what was asked."""


class NotStarted(Stop):
    """No worker or review ran, nothing was spent, and no other slice would do better."""


class DayIsFull(NotStarted):
    code = 0


@contextmanager
def locked(path, wait=True):
    """Hold a file lock, or give False if another has it. The system frees it when the process ends, however it ends."""
    with open(path, "a") as file:
        os.set_inheritable(file.fileno(), True)  # `servo review` holds it too, so nobody starts a second one if hopper is killed
        try:
            fcntl.flock(file, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
            free = True
        except BlockingIOError:
            free = False
        yield free


def is_amount(value):
    return type(value) in (int, float) and 0 <= value < float("inf")


def _event(line):
    event = defaultdict(lambda: None, json.loads(line))
    event["at"] = datetime.fromisoformat(event["time"]).astimezone()
    event["counts"] = event["cap"] if event["cost"] is None else event["cost"]
    run = event["what"] in ("start", "end")
    if not isinstance(event["slice"], str) and event["what"] != "ended":
        raise ValueError(line)
    if run and not (event["run"] and is_amount(event["counts"]) and is_amount(event["until"] or 0)):
        raise ValueError(line)
    return event


class Log:
    def __init__(self, home):
        self.home, self.path, self.unreadable = home, home / "log.jsonl", 0

    def read(self):
        """The events. A line that can't be read is left out, and counted in `unreadable`."""
        events, self.unreadable = [], 0
        for line in self.path.read_text(errors="replace").split("\n") if self.path.exists() else ():
            try:
                events += [_event(line)] if line else []
            except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
                self.unreadable += 1
        return events

    def add(self, what, slice_id, number=None, cost=None, reason=None, **more):
        event = {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "slice": slice_id, "what": what,
                 "try": number, "cost": cost, "reason": reason, **more}
        with open(self.path, "ab+") as file:
            file.seek(max(file.tell() - 1, 0))
            torn = file.read() not in (b"", b"\n")  # by a hopper that was killed as it wrote
            file.write(b"\n" * torn + json.dumps(event).encode() + b"\n")

    def runs(self, events):
        """The workers and reviews: the last line of each. Without a cost one counts as its cap: it still runs, or nobody knows."""
        return {e["run"]: e for e in events if e["what"] in ("start", "end")}.values()

    def used(self):
        now = datetime.now().astimezone()
        return sum(e["counts"] for e in self.runs(self.read()) if e["at"].date() == now.date() or (e["until"] or 0) > now.timestamp())

    def check_room(self, cap, limit):
        used = self.used()
        if round(used + cap, 6) > limit:
            raise DayIsFull(f"the day's limit: ${used:.2f} of ${limit:.2f} is used, and the next run may cost ${cap:.2f}")

    def start(self, slice_id, number, job, cap, minutes, limit, place=None, model=None):
        """Log that a worker or a review starts, if its cap still fits. Returns what its `end` has to say again."""
        with locked(self.home / "log.lock"):  # or two hoppers could both use the last of the limit
            self.check_room(cap, limit)
            run = {"run": os.urandom(6).hex(), "cap": cap}
            self.add("start", slice_id, number, job=job, until=time.time() + minutes * 60, place=place, model=model, **run)
        return run

    def state(self, slice_id, events=None):
        """Where a slice is since it was claimed last, or None. `step` is the last thing that was finished."""
        s = None
        for e in (e for e in (self.read() if events is None else events) if e["slice"] == slice_id):
            what = e["what"]
            if what == "claim":
                s = SimpleNamespace(step=what, base=e["base"], heads=[e["base"]], models=[], failed=[], reruns={}, taken=None, reason=None,
                                    pr=None, pull=None)
            elif not s or what == "lost":
                s = None
            elif what == "start" and e["job"] == "worker":
                s.models, s.step, s.place, s.before = [*s.models, e["model"]], what, e["place"], s.step
            elif what == "end" and e["void"]:  # it didn't start
                s.models, s.step = s.models[:-1], s.before
            elif what not in ("start", "end", "waits"):
                s.reruns.update(e["rerun"] or {})
                s.step, s.reason, s.pr, s.pull = what, e["reason"], e["pr"] or s.pr, e["pull"] or s.pull
                if what == "taken":
                    s.taken, s.heads, s.base = e, [*s.heads, e["head"]], e["base"] or s.base
                elif what == "failed":
                    s.failed = [(e["try"], e["reason"]), *s.failed]  # the last one first
            if s:
                s.tries = len(s.models)
                s.waits = e["reason"] if what == "waits" else None
        return s
