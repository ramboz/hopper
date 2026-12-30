#!/usr/bin/env python3
"""Stands in for `bwrap` on a Mac, for --prove and --dry only: no network, and writing in the named folders alone. Counted runs need Linux."""

import os
import sys

PROFILE = '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "/dev"){})'


def main():
    args, writable, env, folder = sys.argv[1:], [], dict(os.environ), None
    while args and args[0].startswith("--"):
        flag = args.pop(0)
        if flag in ("--ro-bind", "--bind", "--setenv"):
            one, two = args.pop(0), args.pop(0)
            if flag == "--bind":
                writable.append(os.path.realpath(one))
            elif flag == "--setenv":
                env[one] = two
            elif two.endswith("/.gitconfig"):
                env["GIT_CONFIG_GLOBAL"] = one
        elif flag in ("--dev", "--proc", "--tmpfs"):
            args.pop(0)
        elif flag == "--chdir":
            folder = args.pop(0)
        elif flag not in ("--unshare-net", "--unshare-pid", "--die-with-parent"):
            sys.exit(f"bwrap_on_mac: {flag} isn't known")
    env["TMPDIR"] = writable[0]
    os.chdir(folder)
    rules = "".join(f'(subpath "{path}")' for path in writable)
    os.execvpe("sandbox-exec", ["sandbox-exec", "-p", PROFILE.format(rules), *args], env)


if __name__ == "__main__":
    main()
