"""Command line entry point."""

import argparse
import sys

from hopper import claim, next as next_slice


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hopper")
    commands = parser.add_subparsers(dest="command", required=True)
    p_claim = commands.add_parser("claim", help="claim a slice with a create-only branch push")
    p_claim.add_argument("slice_id", metavar="NNN-MM")
    p_claim.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_next = commands.add_parser("next", help="report the slice a pass would take")
    p_next.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_next.add_argument("--verbose", action="store_true", help="say why others were skipped")
    args = parser.parse_args(argv)
    if args.command == "claim":
        return claim.main(args.slice_id, args.remote)
    if args.command == "next":
        return next_slice.main(args.remote, args.verbose)
    return 2


if __name__ == "__main__":
    sys.exit(main())
