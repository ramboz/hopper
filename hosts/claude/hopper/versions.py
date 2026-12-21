"""Slice 001-05: compare the jig and servo plugins a worker will load with the repo's pins.

The pin is `extraKnownMarketplaces.<marketplace>.source.ref` in `.claude/settings.json` at the
tip of the remote's default branch, the commit the worker's worktree will hold. What is
installed is the host's own `plugin list --json`, run in the worker's environment: not the
copies $HOPPER_JIG and $HOPPER_SERVO name, which only hopper calls.
"""

import json
import os
import re
import subprocess

from hopper import claim

SETTINGS = ".claude/settings.json"
PLUGIN = re.compile(r"(jig|servo)(-v[0-9]+)?")
VERSION = re.compile(r"v?([0-9]+\.[0-9]+\.[0-9]+\S*)")
TIMEOUT = 30


def pins(text):
    """{plugin id: ref} for each jig or servo plugin turned on with a pinned marketplace.
    Raises ValueError when the settings cannot be read."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    enabled = data.get("enabledPlugins") or {}
    markets = data.get("extraKnownMarketplaces") or {}
    if not isinstance(enabled, dict) or not isinstance(markets, dict):
        raise ValueError("enabledPlugins and extraKnownMarketplaces must be objects")
    found = {}
    for pid, on in enabled.items():
        name, _, market = str(pid).partition("@")
        if on is not True or not PLUGIN.fullmatch(name):
            continue
        source = (markets.get(market) or {}).get("source") if isinstance(
            markets.get(market), dict) else None
        ref = source.get("ref") if isinstance(source, dict) else None
        if ref:
            found[pid] = str(ref)
    return found


def listing(cmd, env, cwd, timeout=TIMEOUT):
    """(the parsed `plugin list --json` list, None) or (None, why it cannot be read)."""
    name = " ".join(cmd)
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=timeout)
    except OSError as e:
        return None, f"{name}: {e.strerror or e}"
    except subprocess.TimeoutExpired:
        return None, f"{name} took over {timeout:g} seconds"
    if r.returncode != 0:
        return None, f"{name} exited {r.returncode}"
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = None
    if not isinstance(data, list) or not all(isinstance(e, dict) for e in data):
        return None, f"{name} printed something other than a list of plugins"
    return data, None


def same(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def candidates(host, entries, pid, root):
    """(version, where) for each install of pid that the worker could load."""
    name, _, market = pid.partition("@")
    out = []
    for e in entries:
        if host == "claude":
            if e.get("id") != pid:
                continue
            scope = e.get("scope")
            if scope != "user" and not (e.get("projectPath") and same(e["projectPath"], root)):
                continue  # made for another folder: a new worktree does not get it
            # A plugin read from a folder runs as that folder is (folderVersion).
            out.append((str(e.get("folderVersion") or e.get("version")), f"{scope} install"))
        elif e.get("name") == name and e.get("marketplace") == market:
            out.append((str(e.get("version")), "install"))
    return out


def compare(host, root, remote, env):
    """(refusals, warnings, compared). A refusal names a pinned plugin the worker would
    load at another version, or not at all; a warning, why nothing could be compared."""
    try:
        tip = claim.fetch_tip(remote)
        listed = claim.git("ls-tree", "--name-only", tip, "--", SETTINGS).strip()
        text = claim.git("show", f"{tip}:{SETTINGS}") if listed else None
    except claim.GitError as e:
        return [], [f"versions not compared: cannot read {SETTINGS} on {remote}: {e}"], False
    try:
        pinned = pins(text) if text is not None else {}
    except ValueError as e:
        return [], [f"versions not compared: {SETTINGS} cannot be read: {e}"], False
    if not pinned:
        return [], [], False
    odd = [f"{pid} pins {ref!r}" for pid, ref in pinned.items() if not VERSION.fullmatch(ref)]
    if odd:
        return [], [f"versions not compared: not a version: {', '.join(odd)}"], False
    entries, why = listing([host, "plugin", "list", "--json"], env, root)
    if entries is None:
        return [], [f"versions not compared: {why}"], False
    refusals = []
    for pid, ref in pinned.items():
        want = VERSION.fullmatch(ref).group(1)
        found = candidates(host, entries, pid, root)
        if not found:
            refusals.append(f"{pid}: not installed for {host}; the repo pins {ref}")
        for version, where in found:
            if VERSION.fullmatch(version) is None or VERSION.fullmatch(version).group(1) != want:
                refusals.append(f"{pid}: {host} has {version} ({where}); the repo pins {ref}")
    return refusals, [], True
