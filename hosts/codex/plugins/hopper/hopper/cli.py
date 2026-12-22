"""Command line entry point."""

import argparse
import sys

from hopper import claim, claims, release, next as next_slice, run


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hopper")
    commands = parser.add_subparsers(dest="command", required=True)
    p_claim = commands.add_parser("claim", help="claim a slice with a create-only branch push")
    p_claim.add_argument("slice_id", metavar="NNN-MM")
    p_claim.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_next = commands.add_parser("next", help="report the slice a pass would take")
    p_next.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_next.add_argument("--verbose", action="store_true", help="say why others were skipped")
    p_run = commands.add_parser("run", help="run one dispatch pass")
    p_run.add_argument("--once", action="store_true", required=True,
                       help="one pass, then exit (the only mode)")
    p_run.add_argument("--host", required=True, choices=run.HOSTS)
    cap = p_run.add_mutually_exclusive_group()
    cap.add_argument("--budget-usd", help="per-run cap, passed to servo unchanged")
    cap.add_argument("--credits", help="per-run cap, passed to servo unchanged")
    p_run.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_claims = commands.add_parser("claims", help="list claim branches and what they hold")
    p_claims.add_argument("--remote", default="origin", help="git remote (default: origin)")
    p_release = commands.add_parser("release", help="delete an empty claim branch")
    p_release.add_argument("slice_id", metavar="NNN-MM")
    p_release.add_argument("--remote", default="origin", help="git remote (default: origin)")
    args = parser.parse_args(argv)
    if args.command == "claims":
        return claims.main(args.remote)
    if args.command == "release":
        return release.main(args.slice_id, args.remote)
    if args.command == "run":
        caps = [*(["--budget-usd", args.budget_usd] if args.budget_usd else []),
                *(["--credits", args.credits] if args.credits else [])]
        return run.main(args.host, caps, args.remote)
    if args.command == "claim":
        return claim.main(args.slice_id, args.remote)
    if args.command == "next":
        return next_slice.main(args.remote, args.verbose)
    return 2


if __name__ == "__main__":
    sys.exit(main())
