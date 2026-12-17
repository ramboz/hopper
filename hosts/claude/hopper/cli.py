"""Command line entry point."""

import argparse
import sys

from hopper import claim


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hopper")
    commands = parser.add_subparsers(dest="command", required=True)
    p_claim = commands.add_parser("claim", help="claim a slice with a create-only branch push")
    p_claim.add_argument("slice_id", metavar="NNN-MM")
    p_claim.add_argument("--remote", default="origin", help="git remote (default: origin)")
    args = parser.parse_args(argv)
    if args.command == "claim":
        return claim.main(args.slice_id, args.remote)
    return 2


if __name__ == "__main__":
    sys.exit(main())
