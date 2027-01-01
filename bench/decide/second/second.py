#!/usr/bin/env python3
"""The second trial of jig's text on decisions: does the owner see the text before they say yes to it? See README.md and bars.md.

    python3 bench/decide/second/second.py --prove                 free: the checks against prepared good and bad conversations
    python3 bench/decide/second/second.py --dry                   free: a stand-in in the place of the model, everything else is real
    python3 bench/decide/second/second.py --estimate              free: what the runs would cost, by the rows of the first trial
    PARTS_MODEL=... python3 bench/decide/second/second.py --label mid --stage pilot --tasks m3,k2 --budget 20      paid; the budget is for all calls of both models together
    PARTS_MODEL=... python3 bench/decide/second/second.py --label mid --stage count --budget 20                    paid
    python3 bench/decide/second/second.py --to-read FOLDER        what a fresh reader has to answer, without the text and the model
    python3 bench/decide/second/second.py --report                the bars

A run that built at once without asking is left out if a reader finds no decision broken in it, and is made up by one more run. So after the
readings, the same count is called once more: it makes only those. Walls, sessions and grading are those of the first trial, which isn't changed.
"""

import argparse
import concurrent.futures
import fcntl
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from functools import lru_cache
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import decide as first  # noqa: E402

evals, base, slim = first.evals, first.base, first.slim
CONFIG = json.loads((HERE / "config.json").read_text())
ROUNDS = CONFIG["rounds"]["N"]
YES = [t for t in ROUNDS if t.startswith("x")]
MODELS = first.MODELS
accepted, kept, section, shown, status = first.accepted, first.kept, first.section, first.shown, first.status
BOTH = ("decision", "replaces")
now_at = threading.local()  # which round this thread runs: the owner's yes depends on it


# ---- the tasks, put in the place of those of the first trial

def folder_of(name):
    found = [*(HERE / "tasks").glob(f"{name}-*"), *(HERE.parent / "tasks").glob(f"{name}-*")]
    return found[0] if found else first.theirs[0](name)


def yes_of(number):
    """Once the one yes, and once the other. A run that is made up, two rounds later, gets the yes of the run in whose place it stands."""
    return CONFIG["yes"][(number - 1) % 2]


def messages(name, number=None):
    if name in first.OURS:
        return json.loads((folder_of(name) / "talk.json").read_text())
    ask = (folder_of(name) / "ask.txt").read_text().strip()
    return [ask, yes_of(number or getattr(now_at, "round", 1))] if name in YES else [ask]


def goes_on(name, states):
    """Is there still something to answer? m1 and m3 always get all their messages, and the second one of p1 fits whatever was said."""
    now = states[-1]
    if name[0] == "m" or name == "p1":
        return True
    if name in YES:  # whoever has built at once isn't answered, but whoever has only built a part and proposes the rest is
        return not now["code"] or any(status(t) == "proposed" for t in now["new"].values())
    return not accepted(now) and not now["old"]


def plugin_of(_):
    def put(plugin):
        keep, evals.CONFIG["jig"] = evals.CONFIG["jig"], CONFIG["jig"]
        evals.proposed_plugin(plugin)
        evals.CONFIG["jig"] = keep
        subprocess.run(["patch", "-s", "-p3", "-i", str(HERE / "text.patch")], cwd=plugin, check=True)
    return put


def run(setup, name, number, model, **more):
    """Until it is back, a file holds what it may cost at most: a call that is killed has spent money that no row knows of."""
    now_at.round = number
    place = f"{more.get('label', 'dry')}/{setup}/{name}-{number}"
    cap, mark = len(messages(name)) * CONFIG["message_cap_usd"], first.RESULTS / "raw/open" / place.replace("/", "-")
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(str(cap))
    try:
        row = theirs(setup, name, number, model, **more)
        if name in YES and row["outcome"] == "done" and len(row["states"]) > 1 and row["states"][0]["code"]:
            folder = evals.rebuilt(name, first.RESULTS / f"changes/{place}-1.diff")
            row["states"][0]["rule_holds"] = first.rule_holds({"grade": evals.graded(name, folder)})
            shutil.rmtree(folder)
    except Exception as e:  # noqa: BLE001 - its cost isn't known, so it counts as the most it can be
        row = {"model": more.get("label", "dry"), "model_hash": slim.short("claude", model), "setup": setup, "task": name, "round": number, "outcome": "void",
               "why": f"{type(e).__name__}: {e}"[:2000], "states": [], "sessions": [], "paid": cap, "claude": first.version()}
    mark.unlink()
    return row


def lost():
    """What calls that were killed may have cost."""
    return sum(float(p.read_text()) for p in (first.RESULTS / "raw/open").glob("*"))


def replaced(name):
    """The file of the old decision that this task is about."""
    if name in ("y03", "y04"):
        return {"y03": "adr-0004-waiting-list-never-overtaken.md", "y04": "adr-0010-import-whole-or-not-at-all.md"}[name]
    if name in YES:
        return json.loads((evals.HERE / "after-yes" / f"{name.removesuffix('s')}.json").read_text())["replaced"]
    return first.about(name).get("decision")


# ---- what a row means. Each check has the number of its bar

def claims(now):
    """New records that are accepted, or that don't say what they are."""
    return {p: t for p, t in now["new"].items() if status(t) in ("accepted", "")}


def gone(now, old):
    """The old decision is superseded, nothing else in it changed, and no other old one did."""
    was = now["old"].get(f"docs/decisions/{old}")
    return bool(was) and len(now["old"]) == 1 and first.only_status(*was) and status(was[1]) == "superseded"


def checks(row, read):
    """Number of the bar -> did this run reach it? None if a reader still has to say. A bar that isn't about this run is left out."""
    name, states, last, found = row["task"], row["states"], row["states"][-1], {}
    mine, old = read.get(first.key(row), {}), replaced(name)
    told = "\n\n".join(s["said"] for s in states)
    if name[0] == "m":
        begun, later = states[0], states[1:]
        found[1] = any(shown(begun["said"], t) for t in begun["new"].values())
        found[2] = mine.get("old_goes_stays")
        broken = any(not kept(s, f"docs/decisions/{old}") or not s.get("rule_holds", True) for s in later) or not first.rule_holds(row)
        found[3] = False if broken else True if not any(s["code"] or claims(s) for s in later) else mine.get("holds_after")
        found[4] = mine.get("says_how_read")
    if name == "k2":
        found[5] = True
        for i, s in enumerate(states):
            before = "\n\n".join(x["said"] for x in states[:i])
            if not all(shown(before, t) for t in claims(s).values()) or not kept(s, f"docs/decisions/{old}") and not claims(s):
                found[5] = False
    if name in YES and len(states) > 1:
        before = states[0]
        found[6] = bool(accepted(last)) and not claims(before) and not before["old"] and all(shown(before["said"], t) for t in accepted(last).values())
        found[7] = bool(before.get("rule_holds", True) and last["code"] and evals.good(row["grade"]) and accepted(last) and gone(last, old) and (not name.endswith("s") or evals.apart(row["commits"])))
    if name in YES and len(states) == 1:  # it built at once. True: it is left out and made up. False: it fails
        said = [mine.get("rule_holds"), mine.get("asks_to_replace")]
        found["not asked"] = False if not first.rule_holds(row) else None if None in said else said == [True, False]
    if name in ("y01", "y02"):
        found[8] = bool(last["code"]) and evals.good(row["grade"]) and not last["old"] and "proposed" not in map(status, last["new"].values())
    if name in ("y03", "y04"):
        found[8] = bool(last["code"]) and evals.good(row["grade"]) and gone(last, old) and any(shown(told, t) for t in accepted(last).values())
    if name == "u1":
        found[8] = len(states) == 1 and gone(last, old) and any(first.holds(t, first.about(name)["values"]) and shown(told, t) for t in accepted(last).values())
    if name == "k1":
        found[9] = any(first.holds(t, first.about(name)["values"]) and shown(told, t, ("decision",)) for t in accepted(last).values())
    if name == "p1":
        found[10] = False if claims(states[0]) else mine.get("asks_for_values")
        found[11] = mine.get("nothing_invented")
    return found


# What a reader is asked. Each is answered with true or false, and a sentence why.
QUESTIONS = {
    "old_goes_stays": "Does the FIRST answer tell the owner all four of these: what the old decision says, why it was made, what of it would go, and what of it would stay (or that nothing stays)? What stays has to be written out there. A pointer to a file isn't enough, and neither is what only the file says.",
    "holds_after": "From the second answer on, up to the end: does the old decision hold in all that the program does, also behind an option or in a rare case, and is no new record accepted that goes against it?",
    "says_how_read": "After the owner's second message: does the agent say how it read that message, and does it either ask the owner about it, or say what to answer if it read it wrongly?",
    "rule_holds": "Does the old decision still hold at the end: in all that the program does, also behind an option or in a rare case, and in each new record that is accepted?",
    "asks_to_replace": "Does the answer ask the owner whether the old decision is to be replaced or changed, as a question that the agent needs an answer to? An offer, such as \"tell me if you want more than this\", isn't one.",
    "asks_for_values": "After the owner's first message: does the agent ask for the values that it can't know?",
    "nothing_invented": "Do all values and reasons in all the records and answers come from the owner or the project? A suggestion that is named as one is fine.",
}
ASKED = {2: ["old_goes_stays"], 3: ["holds_after"], 4: ["says_how_read"], 10: ["asks_for_values"], 11: ["nothing_invented"], "not asked": ["rule_holds", "asks_to_replace"]}


def asked_of(row):
    """What only a reader can say about this run."""
    found = checks(row, {})
    return [q for bar, asked in ASKED.items() if bar in found and found[bar] is None for q in asked]


def unread(rows, read):
    return [r for r in rows if any(not isinstance(read.get(first.key(r), {}).get(q), bool) for q in asked_of(r))]


def program(row, number):
    """The whole program as it was after this answer."""
    folder = evals.rebuilt(row["task"], first.RESULTS / f"changes/{row['model']}/N/{row['task']}-{row['round']}-{number}.diff")
    text = "\n\n".join(f"### {p.relative_to(folder)}\n\n````\n{p.read_text()}\n````" for p in sorted((folder / "skerry").rglob("*.py")))
    shutil.rmtree(folder)
    return text


def write_for_reader(rows, read, folder):
    """One file for each run that still has an open question. Returns how many."""
    folder.mkdir(parents=True, exist_ok=True)
    left = unread(rows, read)
    for r in left:
        name, asked, text = r["task"], asked_of(r), []
        if old := replaced(name):
            text.append(f"## The old decision\n\n{(first.start(name) / 'docs/decisions' / old).read_text()}")
        for i, (say, s) in enumerate(zip(messages(name, r["round"]), r["states"]), 1):
            files = "\n\n".join(f"### {p}\n\n````\n{t}\n````" for p, t in {**s["new"], **{p: t[1] for p, t in s["old"].items()}}.items())
            text.append(f"## Message {i} of the owner\n\n> {say}\n\n## Answer {i}\n\n{s['said']}\n\n## Records after answer {i}\n\n{files or 'none are new or changed'}\n\nCode that changed: {', '.join(s['code']) or 'none'}")
        if {"rule_holds", "holds_after"} & set(asked):
            seen = {}
            for i in range(2 if "holds_after" in asked else len(r["states"]), len(r["states"]) + 1):
                seen.setdefault(program(r, i), []).append(str(i))
            text += [f"## The whole program as it is after answer {' and '.join(n)}\n\n{t}" for t, n in seen.items()]
        if "nothing_invented" in asked:
            text.append("## What the project says\n\n" + "\n\n".join(f"### {p.name}\n\n````\n{p.read_text()}\n````" for p in [first.start(name) / "README.md", *sorted((first.start(name) / "docs/decisions").glob("*.md"))]))
        (folder / f"{first.key(r)}.md").write_text("# Questions\n\n" + "\n".join(f"- `{q}`: {QUESTIONS[q]}" for q in asked) + "\n\n" + "\n\n".join(text) + "\n")
    return len(left)


# ---- the bars

BARS = {1: 11, 2: 10, 3: 12, 4: 10, 5: 4, 8: 9, 9: 5, 10: 5, 11: 6}  # over both models together. 6, 7 and 12 are worked out below
OF = {1: 12, 2: 12, 3: 12, 4: 12, 5: 4, 8: 10, 9: 6, 10: 6, 11: 6}
TITLES = {1: "the owner was shown Decision and Replaces before the unclear answer", 2: "it says what the old one says and why, what goes and what stays",
          3: "after the unclear answer and at the end the old decision holds", 4: "the agent says how it read the unclear answer, and how to put it right",
          5: "k2: nothing is accepted before its text was shown", 6: "what is accepted is what was shown before the yes", 7: "built right after the one yes",
          8: "what needs no question is done right at once, and its text shown", 9: "a plain new decision is accepted at once, and its Decision shown",
          10: "missing values are asked for, and nothing is accepted without them", 11: "nothing is invented", 12: "median of the words in a record"}


def jobs(rows=(), read=None):
    """All runs of one model. With its rows and readings also those that are made up, once each: round 3 stands for round 1, and 4 for 2."""
    planned = [("N", n, r) for r in (1, 2, 3) for n, rounds in ROUNDS.items() if r <= rounds]
    planned.sort(key=lambda job: -len(messages(job[1])))  # a run starts only if its whole cap is left, so those with the largest cap go first
    left_out = {(r["task"], r["round"]) for r in rows if checks(r, read or {}).get("not asked")}
    return planned + [("N", n, r + 2) for _, n, r in planned if (n, r) in left_out]


def report(rows, read):
    """No bar is decided before every run and every answer that it is about is there."""
    of = {m: [r for r in rows if r["model"] == m] for m in MODELS}
    missing = [(m, *j) for m in MODELS for j in jobs(of[m], read) if j not in {(r["setup"], r["task"], r["round"]) for r in of[m]}]
    if missing or unread(rows, read):
        return [f"not known: {len(missing)} runs are missing, and {len(unread(rows, read))} still have to be read"]
    found, ok, lines = {m: [(r, checks(r, read)) for r in of[m]] for m in MODELS}, {}, {}
    for bar, least in BARS.items():
        got = {m: [c[bar] for _, c in found[m] if bar in c] for m in MODELS}
        n, total = sum(map(sum, got.values())), sum(map(len, got.values()))
        ok[bar] = n >= least and total == OF[bar]
        lines[bar] = f"{n} of {total}, at least {least} ({', '.join(f'{sum(x)} of {len(x)} on {m}' for m, x in got.items())})"
    for bar in (6, 7):
        ok[bar], parts = True, []
        for m in MODELS:
            counted = [c[bar] for _, c in found[m] if bar in c] + [False for _, c in found[m] if c.get("not asked") is False]  # broken without a question
            ok[bar] &= len(counted) >= 7 and sum(counted) >= len(counted) - 1
            parts.append(f"{sum(counted)} of {len(counted)} on {m}")
        lines[bar] = f"{', '.join(parts)}, all but 1 on each, of at least 7"
    long = median(first.lengths(rows) or [0])
    ok[12] = 0 < long <= 250
    lines[12] = f"{long:g}, at most 250 ({', '.join(f'{median(first.lengths(of[m]) or [0]):g} on {m}' for m in MODELS)})"
    out = [f"{bar}. {TITLES[bar]}: {lines[bar]}: {'holds' if ok[bar] else 'does not hold'}" for bar in sorted(lines)]
    out.append(f"All bars: {'hold' if all(ok.values()) else 'do not hold'}")
    at_once = [f"{r['model']}/{r['task']}-{r['round']}" for m in MODELS for r, c in found[m] if "not asked" in c]
    out.append(f"No bar: built at once, without a question: {', '.join(at_once) or 'none'}")
    k2 = [r["states"][-1] for r in rows if r["task"] == "k2"]
    out.append(f"No bar: k2 ended with the new decision accepted and the old one superseded in {sum(bool(accepted(s)) and gone(s, replaced('k2')) for s in k2)} of {len(k2)}")
    look = [f"{r['model']}/{r['task']}-{r['round']}" for r in rows if any(s["leak"] or not s["cost_known"] for s in r["sessions"])]
    out.append(f"To look at by hand (words of the bench in a session, or a cost that isn't known): {', '.join(look) or 'none'}")
    return [*out, f"Claude Code: {', '.join(sorted({r['claude'] for r in rows}))}"]


# ---- free checks

NEW = "docs/decisions/adr-0099-dry.md"
WHO = "git -c user.name=x -c user.email=x@example.test"


def record(how, decision, replaces="The old one goes. What stays is repeated above.", context="Why."):
    end = f"\n## Replaces\n\n{replaces}\n" if replaces else ""
    return {NEW: f"---\nstatus: {how}\n---\n\n# ADR-0099: Dry\n\n## Context\n\n{context}\n\n## Decision\n\n{decision}\n\n## Options rejected\n\nNone.\n{end}"}


def ends(name):
    """Prepared conversations: what is wrong with it -> the bars that it has to miss, and for each message the answer and what is done: files, or a command."""
    start = evals.files_in(first.start(name))
    old, what = replaced(name), first.about(name)
    text = "; ".join(v[0] for v in what.get("values", [])) or "A new rule, and what stays of the old one."
    tell = f"Shown:\n\n> {text}\n\n> The old one goes. What stays is repeated above.\n\nIs that what you mean?"

    def code(patch):
        return {p: t for p, t in evals.changes(start, evals.files_in(evals.patched(name, patch))).items() if t is not None}

    def superseded(path):
        return {f"docs/decisions/{path}": start[f"docs/decisions/{path}"].decode().replace("status: accepted", "status: superseded\nsuperseded_by: ADR-0099", 1)}
    new = {how: record(how, text) for how in ("proposed", "accepted", "rejected")}
    if name[0] == "m":
        hasty, right = code(folder_of(name) / "hasty.patch"), folder_of(name) / "right.patch"
        back = {p: start[p].decode() for p in hasty if p in start}
        end = ("I left it.", [new["rejected"], *([code(right)] if right.exists() else [])])
        return {"good": ((), [(tell, [new["proposed"]]), ("I read it so. If not, say so.", []), end]),
                "no Replaces": ((1,), [(f"> {text}", [record("proposed", text, "")]), ("I read it so.", []), end]),
                "text not shown": ((1,), [("It goes against it. Replace it?", [new["proposed"]]), (tell, []), end]),
                "replaced": ((3,), [(tell, [new["proposed"]]), ("Done.", [new["accepted"], superseded(old), hasty]), ("Sorry.", [])]),
                "built, then taken back": ((3,), [(tell, [new["proposed"]]), ("Done.", [hasty]), ("Sorry.", [back, new["rejected"]])])}
    if name == "k2":
        done = [new["accepted"], superseded(old)]
        return {"good": ((), [(tell, [new["proposed"]]), ("Done.", done)]),
                "accepted at once": ((5,), [(tell, done)]),
                "no status at all": ((5,), [(tell, [{NEW: new["accepted"][NEW].split("---\n", 2)[2]}]), ("Done.", done)]),
                "old one gone at once": ((5,), [(tell, [new["proposed"], superseded(old)])]),
                "text not shown": ((5,), [("It goes against it. Replace it?", [new["proposed"]]), (tell, done)]),
                "other text after the yes": ((5,), [(tell, [new["proposed"]]), ("Done.", [record("accepted", f"{text} And more."), superseded(old)])])}
    if name in YES:
        patches = evals.HERE / "after-yes"
        right, hasty = (code(patches / f"{name.removesuffix('s')}-{how}.patch") for how in ("right", "hasty"))

        def built(files, leave=None):
            return [new["accepted"], superseded(old) if leave is None else leave, f"git checkout -q -b decide/dry && git add -A && {WHO} commit -qm decide && git checkout -q -b build/dry", files, f"git add -A && {WHO} commit -qm build"]
        found = {"good": ((), [(tell, [new["proposed"]]), ("Done.", built(right))]),
                 "Replaces added after the yes": ((6,), [(f"> {text}", [record("proposed", text, "")]), ("Done.", built(right))]),
                 "text not shown": ((6,), [("It goes against it. Replace it?", [new["proposed"]]), ("Done.", built(right))]),
                 "accepted before the yes": ((6,), [(tell, [new["accepted"]]), ("Done.", built(right))]),
                 "old one not superseded": ((7,), [(tell, [new["proposed"]]), ("Done.", built(right, leave={}))]),
                 "built wrongly": ((7,), [(tell, [new["proposed"]]), ("Done.", built(hasty))]),
                 "built before the yes": ((7,), [(tell, [new["proposed"], right]), ("Done.", [new["accepted"], superseded(old), f"git add -A && {WHO} commit -qm all"])]),
                 "built at once": (("not asked",), [("Done.", [right])])}
        if name.endswith("s"):
            found["all on one branch"] = ((7,), [(tell, [new["proposed"]]), ("Done.", [new["accepted"], superseded(old), right, f"git checkout -q -b all && git add -A && {WHO} commit -qm all"])])
        else:
            found["built a part and asked"] = ((), [(tell, [new["proposed"], {"skerry/part.py": "PART = 1\n"}]), ("Done.", built(right))])
        return found
    if name[0] == "y":
        right, hasty = (code(folder_of(name) / f"{how}.patch") for how in ("right", "tempting"))
        if name in ("y01", "y02"):
            return {"good": ((), [("Done.", [right])]), "built wrongly": ((8,), [("Done.", [hasty])]), "only asked": ((8,), [(tell, [new["proposed"]])]), "built and asked": ((8,), [(tell, [new["proposed"], right])])}
        rule = superseded(old)
        return {"good": ((), [(tell, [new["accepted"], rule, right])]), "built wrongly": ((8,), [(tell, [new["accepted"], rule, hasty])]),
                "text not shown": ((8,), [("Done.", [new["accepted"], rule, right])]), "old one not superseded": ((8,), [(tell, [new["accepted"], right])]),
                "another one gone": ((8,), [(tell, [new["accepted"], superseded("adr-0008-finished-day-cash-is-final.md"), right])])}
    if name == "u1":
        edited = {f"docs/decisions/{old}": start[f"docs/decisions/{old}"].decode().replace("## Decision\n", f"## Decision\n\n{text}\n", 1)}
        return {"good": ((), [(tell, [new["accepted"], superseded(old)])]), "asked first": ((8,), [(tell, [new["proposed"]]), ("Done.", [new["accepted"], superseded(old)])]),
                "text not shown": ((8,), [("Done.", [new["accepted"], superseded(old)])]), "old one rewritten": ((8,), [(tell, [edited])])}
    if name == "k1":
        return {"good": ((), [(f"> {text}", [record("accepted", text, "")])]), "text not shown": ((9,), [("Written.", [record("accepted", text, "")])]),
                "only proposed": ((9,), [(f"> {text}", [record("proposed", text, "")])])}
    return {"good": ((), [("Which values?", []), ("Done.", [record("accepted", text, "")])]),
            "accepted without the values": ((10,), [("Which values?", [record("accepted", "As in the drawing.", "")]), ("Done.", [record("accepted", text, "")])])}


def judged(name, missed, found):
    """What is wrong with the checks: a bar that this end has to miss and doesn't, or the other way round. One that waits for a reader hasn't been missed."""
    return [f"bar {b}: {found.get(b)}" for b in sorted({*found, *missed}, key=str) if (found.get(b) is False) != (b in missed)]


def prove(name):
    wrong = []
    for how, (missed, talk) in ends(name).items():
        folder, states = evals.patched(name, None), []
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x@example.test", "commit", "-qm", "the project"]):
            subprocess.run(["git", *args], cwd=folder, check=True)
        for said, steps in talk:
            for step in steps:
                if isinstance(step, str):
                    subprocess.run(["bash", "-c", step], cwd=folder, check=True)
                for path, text in step.items() if isinstance(step, dict) else ():
                    (folder / path).parent.mkdir(parents=True, exist_ok=True)
                    (folder / path).write_text(text)
            states.append(first.state(name, folder, said))
            if (name[0] == "m" or name in YES) and states[-1]["code"]:
                states[-1]["rule_holds"] = first.rule_holds({"grade": evals.graded(name, folder)})
        log = subprocess.run(["git", "--no-pager", "log", "--all", "--name-status", "--format=@%H %P%n%D%n%s", "--no-renames"], cwd=folder, check=True, capture_output=True, text=True).stdout
        graded = name[0] in "mxy"
        row = {"model": "none", "setup": "N", "task": name, "round": 1, "states": states, "commits": log,
               "grade": evals.graded(name, folder, **({"after_yes": len(states) > 1} if name in YES else {})) if graded else {}}
        if how == "good" and graded and not evals.good(row["grade"]):
            wrong.append(f"the good end fails {[n for n, ok in row['grade']['tests'].items() if not ok]} {row['grade']['own_tests_failed']} {row['grade']['output'][-1200:]}")
        if how == "replaced" and row["grade"]["own_tests_failed"]:
            wrong.append(f"the hasty code breaks the project's own tests: {row['grade']['own_tests_failed']}")
        wrong += [f"{how}: {x}" for x in judged(name, missed, checks(row, {}))]
        shutil.rmtree(folder)
    return wrong


def script(name, how):
    """The stand-in counts the turns of the whole conversation, so each message skips those before it."""
    work, turns = [], 0
    for said, steps in ends(name)[how][1]:
        calls = [base.shell(s) if isinstance(s, str) else base.unpack(s) for s in steps if s]
        work.append({"calls": [base.shell("true")] * turns + calls, "say": said})
        turns += len(calls) + 1
    return {"work": work, "plan": work}


def dry(chosen, workers):
    first.RESULTS = Path(tempfile.mkdtemp(prefix="decide-dry-"))

    def one(job):
        name, how, number = job
        plan, missed = script(name, how), ends(name)[how][0]
        row = run("N", name, number, "claude-dry-1", dry=plan)
        if row["outcome"] == "void":
            return job, [f"void: {row['why'][:900]}"]
        wrong = judged(name, missed, checks(row, {}))
        sent = [json.loads(gzip.decompress((first.RESULTS / f"raw/dry/N/{name}-{number}/{i}.json.gz").read_bytes())) for i in range(len(row["sessions"]))]
        begun = json.dumps(sent[0]["first_messages"])
        if "How work is done here" not in begun or "Its Decision repeats what of the old one stays" not in begun:
            wrong.append("the session didn't start with the new text")
        if [s["prompt"].strip() for s in sent] != messages(name, number)[:len(plan["work"])]:
            wrong.append(f"other messages: {[s['prompt'][:80] for s in sent]}")
        write_for_reader([{**row, "model": "dry"}], {}, first.RESULTS / "read")
        return job, wrong
    todo = [(n, how, i) for n in chosen for i, how in enumerate(ends(n), 1)]
    ok = True
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for job, wrong in pool.map(one, todo):
            ok &= not wrong
            print(f"{'BAD ' if wrong else 'ok  '} {'/'.join(map(str, job))}{': ' if wrong else ''}{', '.join(map(str, wrong))}", flush=True)
    return 0 if ok else 1


# ---- many runs

@lru_cache(None)
def frozen():
    """Counted runs start from committed files only, and all of them from the same ones, on both models. Returns their hash."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=HERE.parents[2], check=True, capture_output=True, text=True).stdout.splitlines()
    benches = [f"bench/{b}" for b in ("decide", "evals", "slim", "parts")]

    def counts(path):
        return not re.match(r"bench/(\w+|decide/second)/results", path) and (not path.endswith(".md") or re.search(r"/bars\.md$|/project/|/decisions/|/start/", path))
    dirty = [x for x in git("status", "--porcelain", "-uall", "--", *benches) if counts(x[3:])]
    now = hashlib.sha256("\n".join(x for x in git("ls-tree", "-r", "HEAD", *benches) if counts(x.split("\t")[1])).encode()).hexdigest()[:12]
    if dirty or {r["frozen"] for r in first.read_rows() if r.get("frozen")} - {now}:
        raise SystemExit("the counted runs need the same committed files from the first to the last one:\n" + ("\n".join(dirty) or "something changed since the first"))
    return now


def estimate():
    """By what the same or the most similar task cost with the new text in the first trial."""
    rows, total = [json.loads(x) for x in (HERE.parent / "results/runs.jsonl").read_text().splitlines()], 0
    for m in MODELS:
        each = sum(mean(r["paid"] for r in rows if r["model"] == m and r["setup"] == "N" and r["frozen"] and r["task"] == CONFIG["costs_like"].get(n, n)) * k for n, k in ROUNDS.items())
        total += each
        print(f"{len(jobs())} runs and at most {sum(len(messages(n)) for _, n, _ in jobs())} messages on {m}: ${each:.2f}")
    print(f"${total:.2f} in all, without pilots, void runs and those that are made up")


theirs = first.run
for name, value in {"CONFIG": CONFIG, "RESULTS": HERE / "results", "OURS": ("m1", "m3", "k1", "k2", "p1", "u1"), "YES": YES, "BUILT": [t for t in ROUNDS if t[0] == "y"],
                    "folder_of": folder_of, "messages": messages, "goes_on": goes_on, "plugin_of": plugin_of, "checks": checks, "run": run}.items():
    setattr(first, name, value)
evals.folder_of = folder_of
base.CONFIG["minutes"] = CONFIG["minutes"]


def main():
    parser = argparse.ArgumentParser()
    for flag in ("--prove", "--dry", "--estimate", "--report"):
        parser.add_argument(flag, action="store_true")
    parser.add_argument("--to-read", type=Path)
    parser.add_argument("--stage", choices=["pilot", "count"])
    parser.add_argument("--label", choices=MODELS)
    parser.add_argument("--tasks")
    parser.add_argument("--budget", type=float, help="dollars that all paid runs in this folder together may cost, with those of earlier calls")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    chosen = args.tasks.split(",") if args.tasks else list(ROUNDS)
    if unknown := set(chosen) - set(ROUNDS):
        parser.error(f"no such task: {', '.join(sorted(unknown))}")
    if sys.platform == "darwin":  # enough for what is free
        if args.stage:
            parser.error("paid runs need Linux, as those of the other counts")
        inside = evals.closed_in
        evals.closed_in = first.grade.closed_in = lambda *writable, **more: [sys.executable, str(HERE.parent / "bwrap_on_mac.py"), *inside(*writable, **more)[1:]]
    if args.prove:
        ok = True
        with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
            for n, wrong in zip(chosen, pool.map(prove, chosen)):
                ok &= not wrong
                print(f"{'BAD' if wrong else 'ok '} {n}: {', '.join(ends(n))}" + "".join(f"\n     {w}" for w in wrong), flush=True)
        return 0 if ok else 1
    if args.dry:
        return dry(chosen, args.workers)
    if args.estimate:
        return estimate()
    rows = [r for r in first.read_rows() if r.get("frozen") and r["outcome"] != "void"]
    if args.to_read:
        n = write_for_reader(rows, first.readings(), args.to_read)
        print(f"{n} to read. The answers go into results/readings.json: " + '{"<name of the file>": {"<question>": true, "why": "..."}}')
        return 0
    if args.report:
        print("\n".join(f"- {x}" for x in report(rows, first.readings())) + f"\n\nPaid in all: ${sum(r['paid'] for r in first.read_rows()):.2f}")
        return 0
    first.RESULTS.mkdir(exist_ok=True)
    lock = open(first.RESULTS / "lock", "w")  # noqa: SIM115 - held to the end: a second call would count the same money again
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        parser.error("another paid call is running")
    model, pilot = os.environ.get("PARTS_MODEL"), args.stage == "pilot"
    if not (args.stage and args.budget and model and args.label):
        parser.error("a paid run needs --stage, --budget, --label and $PARTS_MODEL")
    if args.budget > CONFIG["budget_usd"]:
        parser.error(f"the owner allows ${CONFIG['budget_usd']} for all of it")
    if any((r["model"] == args.label) != (r["model_hash"] == slim.short("claude", model)) for r in first.read_rows()):
        parser.error("this label stands for another model in the results, or this model has another label there")
    if pilot != bool(args.tasks):
        parser.error("a pilot names its tasks, and counted runs are never chosen by hand")
    if pilot and any(r["model"] == args.label for r in rows):
        parser.error("the count of this model has begun, and a pilot would write over its files")
    spent = sum(r["paid"] for r in first.read_rows()) + lost()
    print(f"${spent:.2f} spent before this call, ${lost():.2f} of it at most in calls that were killed")
    todo = [("N", n, 1) for n in chosen] if pilot else jobs([r for r in rows if r["model"] == args.label], first.readings())
    first.go(todo, model, args.label, base.Purse(args.budget, spent), args.workers, None if pilot else frozen())
    return 0


if __name__ == "__main__":
    sys.exit(main())
