import argparse
import signal
import sys

from hopper import __version__
from hopper.log import Stop
from hopper.run import Hopper, say
from hopper.worker import SIGNALS


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hopper", description="From a merged plan to a reviewed pull request, with nobody present.")
    parser.add_argument("--version", action="version", version=f"hopper {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="go on with what was left, or build the next slice that is ready")
    run.add_argument("--all", action="store_true", help="one after the other, until none can be started")
    status = commands.add_parser("status", help="what is claimed, stopped or stuck, what is next, and what was spent today")
    status.add_argument("--json", action="store_true", help="the same as data")
    args = parser.parse_args(argv)
    for each in SIGNALS:  # once, and by an exception, so that a worker is stopped and its clone removed
        signal.signal(each, lambda number, _: (signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS), sys.exit(128 + number)))
    sys.stdout.reconfigure(errors="replace")
    try:
        hopper = Hopper()
        if args.command == "status":
            hopper.status(args.json)
        else:
            hopper.run(args.all)
    except (Stop, OSError) as e:
        say(f"hopper stops: {e}")
        return getattr(e, "code", 2)
    return 0
