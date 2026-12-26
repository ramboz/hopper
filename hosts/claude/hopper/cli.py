"""The command line."""

import argparse
import signal
import sys

from hopper.log import Stop
from hopper.run import Hopper, say


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hopper", description="From a merged plan to a draft, with nobody present.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="build the next slice that is ready, and open a draft for it")
    parser.parse_args(argv)
    for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):  # so that a worker is stopped too
        signal.signal(number, lambda number, _: sys.exit(128 + number))
    try:
        Hopper().run()
    except (Stop, OSError) as e:
        say(e)
        return getattr(e, "code", 2)
    return 0
