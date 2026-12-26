"""hopper's log in the shared .git folder: what happened, and what it cost.

`what` is, in the order of a slice's way: `claim` (with `base`), then `lost` or `released` if it didn't last; `start` (with `run`, `cap`, `until`)
and `end` (with `run`) of each worker; `failed`; `pushed` (with `head`); `pr` (with `pr`, `pull`, `stopped`).
"""

import fcntl
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime


class Stop(Exception):
    """hopper can't go on. `code` is its exit code: 0 if that is as it should be."""
    code = 2


class NotStarted(Stop):
    """No worker ran, and nothing was spent."""


@contextmanager
def locked(path, wait=True):
    """Hold a file lock, or give False if another has it. The system frees it when the process ends, however it ends."""
    with open(path, "a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
            return
        yield True


def is_amount(value):
    return type(value) in (int, float) and 0 <= value < float("inf")


def _event(line):
    event = json.loads(line)
    event["at"] = datetime.fromisoformat(event["time"]).astimezone()
    amounts = [event["cap"], event["until"]] if event["what"] == "start" else [event["cost"] or 0]
    if not all(map(is_amount, amounts)) or (event["what"] in ("start", "end") and not isinstance(event["run"], str)):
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

    def check_room(self, cap, limit):
        """Stop if `cap` doesn't fit in today's limit. A run without a cost counts as its cap."""
        events, now, used = self.read(), datetime.now().astimezone(), 0
        ends = {e["run"]: e for e in events if e["what"] == "end"}
        for start in (e for e in events if e["what"] == "start"):
            last = ends.get(start["run"], start)
            if last["at"].date() == now.date() or (last is start and start["until"] > now.timestamp()):
                used += start["cap"] if last["cost"] is None else last["cost"]
        if round(used + cap, 6) > limit:
            stop = NotStarted(f"the day's limit: ${used:.2f} of ${limit:.2f} is used, and the next run may cost ${cap:.2f}")
            stop.code = 0
            raise stop

    def start(self, slice_id, number, cap, minutes, limit):
        """Log that a run starts, if its cap still fits. Returns the run's name, for its `end`."""
        with locked(self.home / "log.lock"):  # or two hoppers could both use the last of the limit
            self.check_room(cap, limit)
            run = os.urandom(6).hex()
            self.add("start", slice_id, number, run=run, cap=cap, until=time.time() + minutes * 60)
        return run
