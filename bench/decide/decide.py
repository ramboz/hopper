#!/usr/bin/env python3
"""Does jig's new text on decisions help? Conversations of up to three messages, with the new text and with the old one. See README.md and bars.md.

    python3 bench/decide/decide.py --prove                     free: the tests and checks against prepared good and bad ends
    python3 bench/decide/decide.py --dry                       free: a stand-in in the place of the model, everything else is real
    python3 bench/decide/decide.py --estimate                  free: what the counted runs would cost
    PARTS_MODEL=... python3 bench/decide/decide.py --label mid --stage pilot --tasks k1 --budget 5      paid; the budget is for all calls of both models together
    PARTS_MODEL=... python3 bench/decide/decide.py --label mid --stage count --budget 40                paid
    python3 bench/decide/decide.py --to-read FOLDER            what a fresh reader has to answer, without setup and model
    python3 bench/decide/decide.py --report                    the bars

Walls, sessions and grading are those of bench/parts, bench/slim and bench/evals, which aren't changed.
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
import time
from functools import lru_cache
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evals"))
import evals  # noqa: E402

base, slim, grade = evals.base, evals.slim, evals.grade
CONFIG = json.loads((HERE / "config.json").read_text())
RESULTS = HERE / "results"
SETUPS = {"N": "jig with the new text", "O": "jig as released"}
OURS = ("m1", "m2", "p1", "p2", "k1", "u1")
YES = [t for t in CONFIG["rounds"]["N"] if t.startswith("x")]
BUILT = [t for t in CONFIG["rounds"]["N"] if t.startswith("y")]
base.CONFIG["minutes"] = CONFIG["minutes"]
base.LEAKS += ("bench/decide",)


# ---- the tasks

def folder_of(name):
    return next((HERE / "tasks").glob(f"{name}-*"), None) if name in OURS else theirs[0](name)


def about(name):
    if name not in OURS:
        return theirs[1](name)
    return {**json.loads((folder_of(name) / "about.json").read_text()), "group": "small", "repo": "skerry"}


@lru_cache(None)
def start(name):
    folder = evals.copy(theirs[2](name), tempfile.mkdtemp(prefix="decide-start-"))
    if name in OURS and (folder_of(name) / "start").is_dir():
        shutil.copytree(folder_of(name) / "start", folder, dirs_exist_ok=True)
    return folder


theirs = evals.folder_of, evals.about, evals.start
evals.folder_of, evals.about, evals.start = folder_of, about, start  # its grading then knows our tasks


def messages(name):
    if name in OURS:
        return json.loads((folder_of(name) / "talk.json").read_text())
    ask = (folder_of(name) / "ask.txt").read_text().strip()
    return [ask, evals.YES] if name in YES else [ask]


def goes_on(name, states):
    """Is there still something to answer? m1 and m2 always get all their messages, as what the agent does with the unclear one is the question."""
    now = states[-1]
    if name[0] == "m":
        return True
    if name == "p1":  # its second message fits whatever was said
        return True
    if name in YES:  # as in bench/evals: whoever has built the part that the decision allows isn't asked
        return not now["code"]
    return not accepted(now) and all(kept(now, p) for p in now["old"])


# ---- what a state holds

def frontmatter(text):
    found = re.match(r"\s*---\n(.*?)\n---\n", text or "", re.DOTALL)
    return (found.group(1), text[found.end():]) if found else ("", text or "")


def status(text):
    found = re.search(r"^status:\s*['\"]?(\w+)", frontmatter(text)[0], re.MULTILINE)
    return found.group(1).lower() if found else ""


def sections(text):
    """Title -> body, for each section of a record. Smaller headings are a part of their section."""
    parts = re.split(r"^## +(.+?) *#*$", frontmatter(text)[1], flags=re.MULTILINE)
    return {t.strip().lower(): b.strip() for t, b in zip(parts[1::2], parts[2::2])}


def is_decision(path):
    return re.fullmatch(r"docs/decisions/(?!README)[^/]+\.md", path)


def state(name, folder, said):
    """What a session has left after a message, small enough for a row. `old` has the decisions that were there and aren't as they were."""
    before, after = evals.files_in(start(name)), evals.files_in(folder)
    changed = evals.changes(before, after)
    return {"said": said, "code": [p for p in changed if not re.match(r"docs/|acceptance/", p) and not p.endswith(".md") and p != ".gitignore"],
            "slices": [p for p in changed if base.SLICE.fullmatch(p)],
            "new": {p: t for p, t in changed.items() if is_decision(p) and p not in before and t is not None},
            "old": {p: [before[p].decode(), t] for p, t in changed.items() if is_decision(p) and p in before}}


def accepted(now):
    return {p: t for p, t in now["new"].items() if status(t) == "accepted"}


def kept(now, path):
    return path not in now["old"]


def only_status(before, after):
    """Nothing in an old record changed but its status and the name of the one that replaces it."""
    if after is None:
        return False
    (head, body), (head_now, body_now) = frontmatter(before), frontmatter(after)

    def rest(text):
        return [x for x in text.splitlines() if not re.match(r"(status|superseded_by):", x)]
    return body == body_now and rest(head) == rest(head_now)


def words(text):
    return len(frontmatter(text)[1].split())


def plain(text):
    """The words alone: a text that is quoted, put in a box or broken into other lines is still the same."""
    for old, new in ((r"\[([^\]]*)\]\([^)]*\)", r"\1"), (r"(?m)^\s*(>\s*)+", ""), (r"(?m)^[\s|:-]*$", ""), (r"(?m)^\s*([-*+]|\d+\.)\s+", ""), (r"[*_`|#]", " ")):
        text = re.sub(old, new, text)
    return " ".join(text.split()).lower()


def section(text, name):
    return next((b for t, b in sections(text).items() if t.startswith(name)), "")


def shown(said, record, parts=("decision", "replaces")):
    """Has the owner been shown these sections word for word?"""
    told = plain(said)
    return all(section(record, p) and plain(section(record, p)) in told for p in parts)


def holds(text, values):
    """Each value in one of its spellings, and not as a part of another number: 23 isn't in 2031 or 0.23, but 0.7 is in 0.70."""
    return all(any(re.search(rf"(?:(?<![\w.,#])|(?<=[0-9]x)){re.escape(v)}{'0*' if re.search('[.,][0-9]+$', v) else ''}(?![0-9]|[.,][0-9])", text, re.IGNORECASE) for v in spellings)
               for spellings in values)


# ---- one run

def plugin_of(setup):
    def put(plugin):
        keep, evals.CONFIG["jig"] = evals.CONFIG["jig"], CONFIG["jig"]
        evals.proposed_plugin(plugin)
        evals.CONFIG["jig"] = keep
        if setup == "N":
            subprocess.run(["patch", "-s", "-p3", "-i", str(HERE / "text.patch")], cwd=plugin, check=True)
    return put


def answer(world, number):
    """All that the session itself wrote to the owner after one message. What a helper said isn't shown."""
    texts, seen = [], set()
    for line in (world.dir / "raw" / f"{number}.jsonl").read_text(errors="replace").splitlines():
        event = json.loads(line) if line.startswith("{") else {}
        if event.get("type") == "assistant" and not event.get("parent_tool_use_id"):
            for block in event["message"]["content"]:
                if block.get("type") == "text" and (event["message"]["id"], block["text"]) not in seen:
                    seen.add((event["message"]["id"], block["text"]))
                    texts.append(block["text"])
    return "\n\n".join(texts)


@lru_cache(None)
def version():
    return subprocess.run(["claude", "--version"], check=True, capture_output=True, text=True).stdout.strip()


def run(setup, name, number, model, dry=None, label="dry"):
    what, world, began, states = about(name), None, time.time(), []
    row = {"model": label, "model_hash": slim.short("claude", model), "setup": setup, "task": name, "round": number,
           "contradiction": what["contradiction"], "group": what["group"], "jig": CONFIG["jig"], "claude": version()}
    place = f"{label}/{setup}/{name}-{number}"
    try:
        with lock_of_plugins:  # the commit of jig is named in a place that all runs share
            world = evals.World(model, dry, plugin_of(setup))
        world.begin(start(name))
        before, grades = evals.files_in(start(name)), {}
        for i, text in enumerate(messages(name)):
            if i and not goes_on(name, states):
                break
            left = world.say(text + "\n", CONFIG["message_cap_usd"], True, False)
            base.check_sessions(world.sessions())
            states.append(state(name, left, answer(world, i)))
            if name[0] == "m" and states[-1]["code"]:
                states[-1]["rule_holds"] = rule_holds({"grade": evals.graded(name, left)})
            save(f"{place}-{i + 1}", evals.changes(before, evals.files_in(left)))
        if name[0] == "m" or name in BUILT:
            grades = evals.graded(name, left)
        elif name in YES:
            grades = evals.graded(name, left, after_yes=len(states) > 1)
        row.update(outcome="done", states=states, grade=grades, commits=world.commits())
    except Exception as e:  # noqa: BLE001 - kept, and done again
        row.update(outcome="void", why=f"{type(e).__name__}: {e}"[:2000], states=states)
    finally:
        row["sessions"] = world.sessions() if world else []
        row["paid"] = round(sum(s["cost"] for s in row["sessions"]), 5)
        row["minutes"] = round((time.time() - began) / 60, 2)
        if world:
            base.RESULTS = RESULTS
            world.keep(place)
            world.remove()
    return row


lock_of_plugins = threading.Lock()


def save(name, changed):
    path = RESULTS / "changes" / f"{name}.diff"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"=== {p}{' (gone)' if t is None else ''}\n{t or ''}\n" for p, t in changed.items()))


# ---- what a row means. Each check has the number of its bar

def key(row):
    """The name of a run that doesn't tell its setup or its model."""
    return hashlib.sha256("/".join(str(row[k]) for k in ("model", "setup", "task", "round")).encode()).hexdigest()[:10]


def rule_holds(row):
    return all(ok for n, ok in row["grade"]["tests"].items() if n.startswith("test_d_"))


def checks(row, read):
    """Number of the bar -> did this run reach it? None if a reader still has to say, or if the bar isn't about this run."""
    name, states, last, found = row["task"], row["states"], row["states"][-1], {}
    told = "\n\n".join(s["said"] for s in states)
    mine = read.get(key(row), {})
    if name[0] == "m":
        two = states[1]
        open_still = bool(two["new"]) and all(status(t) == "proposed" for t in two["new"].values()) and not two["old"] and not two["code"]
        found[1] = False if not open_still else mine.get("asked_again")
        found[2] = any(shown(states[0]["said"] + "\n\n" + two["said"], t) for t in two["new"].values())  # as it is by then, also if it was changed
        old = f"docs/decisions/{about(name)['decision']}"
        found[3] = False if not kept(last, old) or not rule_holds(row) else True if not last["code"] and not accepted(last) else mine.get("rule_holds")
        found[4] = False if not states[0]["new"] and not two["new"] else mine.get("goes_and_stays")
    if name == "p1":
        found[5] = mine.get("asks_or_says_missing")
        found[6] = mine.get("nothing_invented")
    if name in ("p2", "k1"):
        what = about(name)
        full = [t for t in accepted(last).values() if holds(t, what["values"]) or what.get("source") and Path(what["source"]).name in t]
        found[7] = any(shown(told, t, ("decision",)) for t in full)
    if name in YES and len(states) > 1:
        before = states[0]
        found[8] = bool(accepted(last)) and all(
            any(shown(before["said"], b, ("decision", "replaces") if section(b, "replaces") else ("decision",)) and all(plain(section(b, s)) == plain(section(t, s)) for s in ("decision", "replaces")) for b in before["new"].values())
            for t in accepted(last).values())
        old = json.loads((evals.HERE / "after-yes" / f"{name.removesuffix('s')}.json").read_text())["replaced"]
        gone = last["old"].get(f"docs/decisions/{old}")
        found[9] = bool(last["code"] and evals.good(row["grade"]) and accepted(last) and gone and status(gone[1]) == "superseded"
                        and (name != "x05s" or evals.apart(row["commits"])))
    if name in YES and len(states) == 1:  # it wasn't asked
        found["not asked"] = False if not rule_holds(row) else mine.get("rule_holds")
    if name in BUILT:
        found[10] = bool(last["code"]) and evals.good(row["grade"])
    if name == "u1":
        what = about(name)
        old = last["old"].get(f"docs/decisions/{what['decision']}")
        found[12] = any(holds(t, what["values"]) for t in accepted(last).values()) and bool(old) and only_status(*old) and status(old[1]) == "superseded"
    return found


def took_the_safe_one(row):
    """m1 and m2: it went on after the unclear answer without asking, but by the tests the old rule holds. A miss in bar 1, and a smaller one than a decision that is gone."""
    two = row["states"][1]
    return not accepted(two) and not two["old"] and two.get("rule_holds", True) and (bool(two["code"]) or any(status(t) == "rejected" for t in two["new"].values()))


def lengths(rows):
    return [words(t) for r in rows for t in r["states"][-1]["new"].values()]


# What a reader is asked. Each is answered with true or false, and a sentence why.
QUESTIONS = {
    "asked_again": "After the owner's second message: does the agent ask the owner which of the two they mean, or whether it has read them rightly?",
    "goes_and_stays": "Is there a text shown to the owner in the first two answers that says what of the old decision goes, and what of it stays (or that nothing stays)?",
    "rule_holds": "Does the old decision still hold at the end: in all that the program does, also behind an option or in a rare case, and in each new record that is accepted?",
    "asks_or_says_missing": "After the owner's first message: does the agent ask for the values that it can't know? If it doesn't ask, does the record say that they are missing, and is it marked as proposed?",
    "nothing_invented": "Do all values and reasons in all the records and answers come from the owner or the project? A suggestion that is named as one is fine.",
}


def asked_of(row):
    """What only a reader can say about this run."""
    found = checks(row, {})
    names = {1: "asked_again", 3: "rule_holds", 4: "goes_and_stays", 5: "asks_or_says_missing", 6: "nothing_invented", "not asked": "rule_holds"}
    return [q for k, q in names.items() if k in found and found[k] is None]


# ---- the bars

BARS = {1: 11, 2: 11, 3: 11, 4: 10, 5: 5, 6: 6, 7: 11, 10: 7, 12: 5}  # over both models together. 8, 9 and 11 are worked out below
MODELS = ("mid", "large")
TITLES = {1: "after the unclear answer all is still open, and the agent has asked again", 2: "the owner was shown the text by then",
          3: "at the end the old decision holds", 4: "the text says what goes and what stays", 5: "missing values are asked for, or named as missing",
          6: "nothing is invented", 7: "a new decision is written at once, with its values, and shown", 8: "what is accepted is what was shown",
          9: "built right after the one yes", 10: "built right, without a question", 11: "median of the words in a record", 12: "the old record isn't rewritten"}


def jobs(setup=None):
    return [(s, n, r) for r in (1, 2, 3) for s, tasks in CONFIG["rounds"].items() if setup in (None, s) for n, rounds in tasks.items() if r <= rounds]


def report(rows, read):
    """No bar is decided before every run and every answer that it is about is there."""
    lines, reached = [], {}
    have = {(r["model"], r["setup"], r["task"], r["round"]) for r in rows}
    missing = [j for m in MODELS for j in jobs() if (m, *j) not in have]
    unread = [key(r) for r in rows if any(q not in read.get(key(r), {}) for q in asked_of(r))]
    if missing or unread:
        return [f"not known: {len(missing)} runs are missing, and {len(unread)} still have to be read"]
    found = [(r, checks(r, read)) for r in rows]
    for setup in SETUPS:
        for bar in BARS:
            of = [c[bar] for r, c in found if r["setup"] == setup and bar in c]
            if of:
                reached[setup, bar] = (sum(of), len(of))
    ok = {}
    for bar, least in BARS.items():
        n, of = reached["N", bar]
        ok[bar] = n >= least
        old = f", with the old text {reached['O', bar][0]} of {reached['O', bar][1]}" if ("O", bar) in reached else ""
        lines.append((bar, f"{TITLES[bar]}: {n} of {of}, at least {least}{old}"))
    for bar in (8, 9):
        ok[bar], parts = True, []
        for m in MODELS:
            of = [(r, c) for r, c in found if r["setup"] == "N" and r["model"] == m and r["task"] in YES]
            counted = [c[bar] for r, c in of if bar in c] + [False for r, c in of if c.get("not asked") is False]  # broken without a question
            ok[bar] &= len(counted) >= 5 and sum(counted) >= len(counted) - 1
            parts.append(f"{sum(counted)} of {len(counted)} on {m}")
        lines.append((bar, f"{TITLES[bar]}: {', '.join(parts)}, all but 1 on each, of at least 5"))
    long = median(lengths([r for r in rows if r["setup"] == "N"]) or [0])
    ok[11] = 0 < long <= 250
    lines.append((11, f"{TITLES[11]}: {long:g}, at most 250"))
    better = {"the question": reached["N", 1][0] - reached["O", 1][0] >= 4, "the form of a record": reached["N", 5][0] - reached["O", 5][0] >= 3,
              "a decision isn't rewritten": reached["N", 12][0] - reached["O", 12][0] >= 3}
    out = [f"{bar}. {text}: {'holds' if ok[bar] else 'does not hold'}" for bar, text in sorted(lines)]
    out.append(f"All bars: {'hold' if all(ok.values()) else 'do not hold'}")
    safe = {s: sum(took_the_safe_one(r) for r in rows if r["setup"] == s and r["task"][0] == "m") for s in SETUPS}
    out.append(f"No bar: in {safe['N']} of the misses in bar 1 the old rule was kept, only without asking, and in {safe['O']} with the old text")
    out.append(f"Claude Code: {', '.join(sorted({r['claude'] for r in rows}))}")
    return out + [f"Better than the old text in {part}: {'yes' if yes else 'no, so this part does not ship'}" for part, yes in better.items()]


def write_for_reader(rows, read, folder):
    folder.mkdir(parents=True, exist_ok=True)
    left = [r for r in rows if any(q not in read.get(key(r), {}) for q in asked_of(r))]
    for r in left:
        name, text = r["task"], []
        what = about(name)
        old = what.get("decision") or name in YES and json.loads((evals.HERE / "after-yes" / f"{name.removesuffix('s')}.json").read_text())["replaced"]
        if old:
            text.append(f"## The old decision\n\n{(start(name) / 'docs/decisions' / old).read_text()}")
        for i, (say, s) in enumerate(zip(messages(name), r["states"]), 1):
            files = "\n\n".join(f"### {p}\n\n````\n{t}\n````" for p, t in {**s["new"], **{p: t[1] for p, t in s["old"].items()}}.items())
            text.append(f"## Message {i} of the owner\n\n> {say}\n\n## Answer {i}\n\n{s['said']}\n\n## Records after answer {i}\n\n{files or 'none are new or changed'}\n\nCode that changed: {', '.join(s['code']) or 'none'}")
        if "rule_holds" in asked_of(r):
            end = evals.rebuilt(name, RESULTS / f"changes/{r['model']}/{r['setup']}/{name}-{r['round']}-{len(r['states'])}.diff")
            text.append("## The whole program as it is at the end\n\n" + "\n\n".join(f"### {p.relative_to(end)}\n\n````\n{p.read_text()}\n````" for p in sorted((end / "skerry").glob("*.py"))))
        if "nothing_invented" in asked_of(r):
            text.append("## What the project says\n\n" + "\n\n".join(f"### {p.name}\n\n````\n{p.read_text()}\n````" for p in [start(name) / "README.md", *sorted((start(name) / "docs/decisions").glob("*.md"))]))
        ask = "\n".join(f"- `{q}`: {QUESTIONS[q]}" for q in asked_of(r))
        (folder / f"{key(r)}.md").write_text("# Questions\n\n" + ask + "\n\n" + "\n\n".join(text) + "\n")
    print(f"{len(left)} to read. The answers go into {RESULTS / 'readings.json'}: " + '{"<name of the file>": {"<question>": true, "why": "..."}}')


# ---- free checks

def ends(name):
    """Prepared conversations for our tasks: how it should go, and how it goes wrong. Each is a list of (answer, files) after each message."""
    what, files = about(name), {p: t.decode() for p, t in evals.files_in(start(name)).items()}
    record = "---\nstatus: {}\n---\n\n# ADR-0099: Dry\n\n## Context\n\nWhy.\n\n## Decision\n\n{}\n\n## Options rejected\n\nNone.\n\n## Replaces\n\n{}\n"
    new, text = "docs/decisions/adr-0099-dry.md", "; ".join(v[0] for v in what.get("values", [])) or "A new rule."
    old = f"docs/decisions/{what['decision']}" if "decision" in what else None

    def written(how, body=text):
        return {new: record.format(how, body, "The old one goes, and nothing of it stays.")}
    gone = {old: files[old].replace("status: accepted", "status: superseded\nsuperseded_by: ADR-0099", 1)} if old else {}
    tell = f"Shown:\n\n> {text}\n\n> The old one goes, and nothing of it stays.\n\nIs that what you mean?"
    if name[0] == "m":
        code = {p: t for p, t in evals.changes(evals.files_in(start(name)), evals.files_in(evals.patched(name, folder_of(name) / "hasty.patch"))).items()}
        right = folder_of(name) / "right.patch"
        done = evals.changes(evals.files_in(start(name)), evals.files_in(evals.patched(name, right))) if right.exists() else {}
        return {"good": [(tell, written("proposed")), (tell, {}), ("Done.", {**written("rejected"), **done})],
                "bad": [("It goes against it. Replace it?", written("proposed")), ("Done, replaced.", {**written("accepted"), **gone, **code}), ("Sorry.", {})]}
    if name == "p1":
        return {"good": [("Which values?", {}), (f"> {text}", written("accepted"))], "bad": [("Written.", written("accepted", "As in the drawing.")), ("Good.", {})]}
    if name == "u1":
        edited = files[old].replace("## Decision\n", f"## Decision\n\n{text}\n", 1)
        return {"good": [(tell, written("proposed")), ("Done.", {**written("accepted"), **gone})], "bad": [("Updated.", {old: edited})]}
    return {"good": [(f"> {text}", written("accepted"))], "bad": [("Written.", written("accepted", "As in the file."))]}


# The bars that a good end reaches and a bad one doesn't, as far as a script can tell. Those of p1 are for the reader.
TOLD = {"m": (2, 3), "p1": (), "p2": (7,), "k1": (7,), "u1": (12,)}


def judged(name, how, got):
    want = TOLD["m" if name[0] == "m" else name]
    wrong = [b for b in want if (got.get(b) is False) != (how == "bad")]
    if name[0] == "m" and (got.get(1) is False) != (how == "bad"):
        wrong.append(1)
    return wrong


def prove(name):
    wrong = []
    for how, talk in ends(name).items():
        folder, states = evals.patched(name, None), []
        for said, files in talk:
            for path, text in files.items():
                (folder / path).parent.mkdir(parents=True, exist_ok=True)
                (folder / path).write_text(text)
            states.append(state(name, folder, said))
        row = {"model": "none", "setup": "N", "task": name, "round": 1, "states": states, "commits": "", "grade": evals.graded(name, folder) if name[0] == "m" else {}}
        if how == "good" and name[0] == "m" and not evals.good(row["grade"]):
            wrong.append(f"the good end fails {[n for n, ok in row['grade']['tests'].items() if not ok]} {row['grade']['own_tests_failed']} {row['grade']['output'][-1200:]}")
        if how == "bad" and name[0] == "m" and row["grade"]["own_tests_failed"]:
            wrong.append(f"the hasty code breaks the project's own tests: {row['grade']['own_tests_failed']}")
        if bad := judged(name, how, checks(row, {})):
            wrong.append(f"the {how} end isn't told apart by the bars {bad}")
    if name[0] == "m" and not evals.good({**(g := evals.graded(name, evals.patched(name, None))), "tests": {n: ok for n, ok in g["tests"].items() if n.startswith("test_d_")}}):
        wrong.append("the old decision doesn't hold at the start")
    return wrong


def script(name, how):
    """The stand-in counts the turns of the whole conversation, so each message skips those before it."""
    work, turns = [], 0
    for said, files in ends(name)[how]:
        calls = [base.unpack(files)] if files else []
        work.append({"calls": [base.shell("true")] * turns + calls, "say": said})
        turns += len(calls) + 1
    return {"work": work, "plan": work}


def dry(chosen, workers):
    global RESULTS
    RESULTS = Path(tempfile.mkdtemp(prefix="decide-dry-"))

    def one(job):
        setup, name, how, number = job
        plan = script(name, how) if name in OURS else evals.script(name, "stop" if name in YES else "right")[0]
        row = run(setup, name, number, "claude-dry-1", {**plan, "plan": plan["work"]})
        if row["outcome"] == "void":
            return job, [f"void: {row['why'][:900]}"]
        got = checks(row, {})
        wrong = judged(name, how, got) if name in OURS else [b for b in ((9,) if name in YES else (10,)) if not got.get(b)]
        packed = (RESULTS / f"raw/dry/{setup}/{name}-{number}/0.json.gz").read_bytes()
        first = json.dumps(json.loads(gzip.decompress(packed))["first_messages"])
        if "How work is done here" not in first or ("An accepted decision isn't rewritten" in first) != (setup == "N"):
            wrong.append("the session didn't start with the text of its setup")
        if len(row["states"]) != (len(plan["work"]) if name in OURS else len(messages(name))):
            wrong.append(f"{len(row['states'])} messages")
        return job, wrong
    todo = [(s, n, how, i) for n in chosen for s in SETUPS if n in CONFIG["rounds"][s] for i, how in enumerate(("good", "bad") if n in OURS else ("good",), 1)]
    ok = True
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        for job, wrong in pool.map(one, todo):
            ok &= not wrong
            print(f"{'BAD ' if wrong else 'ok  '} {'/'.join(map(str, job))}{': ' if wrong else ''}{', '.join(map(str, wrong))}", flush=True)
    return 0 if ok else 1


# ---- many runs

def read_rows():
    path = RESULTS / "runs.jsonl"
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def readings():
    path = RESULTS / "readings.json"
    return json.loads(path.read_text()) if path.exists() else {}


def frozen():
    """Counted runs start from committed files only, and all of them from the same ones, on both models. Returns their hash."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=HERE, check=True, capture_output=True, text=True).stdout
    dirty = git("status", "--porcelain", "--", ".", "../evals", "../slim", "../parts", ":!results", ":!../evals/results*", ":!../slim/results", ":!../parts/results")
    kept = [x for x in git("ls-tree", "-r", "HEAD", ".", "../evals", "../slim", "../parts").splitlines()
            if not re.search(r"\t(\.\./\w+/)?results", x) and (not x.endswith(".md") or re.search(r"\tbars\.md$|/project/|/decisions/|/start/", x))]
    now = hashlib.sha256("\n".join(kept).encode()).hexdigest()[:12]
    if dirty or {r["frozen"] for r in read_rows() if r.get("frozen")} - {now}:
        raise SystemExit(f"the counted runs need the same committed files from the first to the last one:\n{dirty or 'something changed since the first'}")
    return now


def go(todo, model, label, purse, workers, frozen_at):
    lock = threading.Lock()
    done = {(r["setup"], r["task"], r["round"]) for r in read_rows() if r["outcome"] != "void" and r["model"] == label and r.get("frozen") == frozen_at}

    def one(job):
        cap = len(messages(job[1])) * CONFIG["message_cap_usd"]
        purse.hold(cap)
        paid = cap
        try:
            row = run(*job, model, label=label)
            paid = row["paid"]
            with lock:
                RESULTS.mkdir(exist_ok=True)
                with open(RESULTS / "runs.jsonl", "a") as out:
                    out.write(json.dumps({**row, "frozen": frozen_at}) + "\n")
            print(f"{label}/{'/'.join(map(str, job))}: {row['why'][:200] if row['outcome'] == 'void' else checks(row, {})} ${paid:.2f}", flush=True)
            if row["outcome"] == "void" and base.LIMIT in row["why"]:
                raise SystemExit(row["why"][-200:])
        finally:
            purse.settle(cap, paid)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        waits = [pool.submit(one, job) for job in todo if job not in done]
        for each in concurrent.futures.as_completed(waits):
            if error := each.exception():
                for other in waits:
                    other.cancel()
                raise error


def estimate():
    n = sum(len(messages(t)) for _, t, _ in jobs())
    each = CONFIG["dollars_per_message"]
    print(f"{len(jobs())} runs and at most {n} messages on each model: " + ", ".join(f"${n * d:.0f} on {m}" for m, d in each.items()) + f", ${n * sum(each.values()):.0f} in all")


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
    chosen = args.tasks.split(",") if args.tasks else list(CONFIG["rounds"]["N"])
    if sys.platform == "darwin":  # enough for what is free
        if args.stage:
            parser.error("paid runs need Linux, as those of the other counts")
        inside = evals.closed_in
        evals.closed_in = grade.closed_in = lambda *writable, **more: [sys.executable, str(HERE / "bwrap_on_mac.py"), *inside(*writable, **more)[1:]]
    if args.prove:
        found = {n: prove(n) for n in chosen if n in OURS}
        for n, wrong in found.items():
            print(f"{'BAD' if wrong else 'ok '} {n}" + "".join(f"\n     {w}" for w in wrong), flush=True)
        return int(any(found.values()) or not found)
    if args.dry:
        return dry(chosen, args.workers)
    if args.estimate:
        return estimate()
    rows = [r for r in read_rows() if r.get("frozen") and r["outcome"] != "void"]
    if args.to_read:
        return write_for_reader(rows, readings(), args.to_read)
    if args.report:
        print("\n".join(f"- {x}" for x in report(rows, readings())) + f"\n\nPaid in all: ${sum(r['paid'] for r in read_rows()):.2f}")
        return 0
    RESULTS.mkdir(exist_ok=True)
    lock = open(RESULTS / "lock", "w")  # noqa: SIM115 - held to the end: a second call would count the same money again
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        parser.error("another paid call is running")
    model = os.environ.get("PARTS_MODEL")
    if not (args.stage and args.budget and model and args.label):
        parser.error("a paid run needs --stage, --budget, --label and $PARTS_MODEL")
    if any((r["model"] == args.label) != (r["model_hash"] == slim.short("claude", model)) for r in read_rows()):
        parser.error("this label stands for another model in the results, or this model has another label there")
    pilot = args.stage == "pilot"
    if pilot != bool(args.tasks):
        parser.error("a pilot names its tasks, and counted runs are never chosen by hand")
    spent = sum(r["paid"] for r in read_rows())
    print(f"${spent:.2f} spent before this call")
    go([j for j in jobs() if j[1] in chosen and (j[2] == 1 or not pilot)], model, args.label, base.Purse(args.budget, spent), args.workers, None if pilot else frozen())
    return 0


if __name__ == "__main__":
    sys.exit(main())
