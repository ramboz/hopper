"""Slice 007-08: a pull request says what changes, in the worker's words, and those can't do anything on GitHub."""

import json

import pytest
from stand_ins import MODEL, a_slice

HEADINGS = ["## What changes", "## How", "## What to look at", "## Tests"]
NOTE = "The worker wrote the text below, and hopper hasn't checked it."
NONE = "The worker left no description. This is how the slice begins:"
GOOD = """## What changes

`shop total` takes the discount off. Before, it printed `100`:

```bash
$ shop total --json | head -1
{"total": 90, "note": "10% off"}
```

## How

1. `shop/total.py` reads the discount.
   - Only once: see `Total.read`.
2. The rest is *as before*.

## What to look at

| Case | Result |
|---|---|
| No discount | 100 |

- [x] The slice doesn't say what -5 is. I refuse it.

---

## Tests

All 12 tests pass. I didn't try Windows. Before: 3 failed. ~~~ a < b && b > c, 50% & more, café 👍"""
FILLER = "\n\n" + "This change is explained in so many words that nobody could say that there are too few of them for a description of it."


def says(world, text, act="build()"):
    world.act(f"{act}\nsay = {text!r}")


def first_line(world, number=1, model=MODEL, cost="$0.25", commit=None):
    where = f"https://github.example/bob/shop/blob/{commit or world.tip('hopper/001-01')}/{world.path('001-01')}"
    return f"[Slice 001-01]({where}), built by hopper with nobody present: try {number} with {model}, {cost}."


def body(world):
    pull, = world.github["pulls"]
    return pull["body"]


def shown(world, text):
    """What the pull request makes of it."""
    says(world, text + FILLER)
    world.run()
    before, note, after = body(world).partition(f"\n\n{NOTE}\n\n")
    assert before == first_line(world) and note and after.endswith(FILLER)
    return after[:-len(FILLER)]


# 1. The prompt.
def test_every_worker_is_asked_for_it(ready):
    ready.act("if 'refused' in prompt or 'failed' in prompt: build()\nelse: write('x', 'x'); commit()")
    ready.run()
    first, second = (call["prompt"] for call in ready.lines())
    for prompt in (first, second):
        lines = prompt.splitlines()
        assert set(HEADINGS) <= set(lines)
        places = [lines.index(x) for x in HEADINGS]
        assert places == sorted(places) and all(len(lines[n + 1]) > 20 and not lines[n + 1].startswith("#") for n in places)
        for words in ("last message", "pull request", "400 words", "example", "`## Notes`", "didn't try", "decision"):
            assert words in prompt
        assert "@" not in prompt.replace("@CLAUDE.md\n", "", 1)


# 2. and 4. What it says.
def test_the_pull_request_has_the_worker_s_text_as_it_is(ready):
    says(ready, f"\n{GOOD}\n\n")
    ready.run()
    assert body(ready) == f"{first_line(ready)}\n\n{NOTE}\n\n{GOOD}"
    assert ready.events("ready") and len(ready.lines()) == 1


def test_a_cost_that_is_not_known(ready):
    says(ready, GOOD, "build(); cost = None")
    ready.run()
    assert body(ready).startswith(f"{first_line(ready, cost='cost not known')}\n\n{NOTE}\n\n## What changes")


# 3. It survives.
@pytest.mark.parametrize("text,note", [(GOOD, NOTE), ("Done.", NONE)], ids=["text", "none"])
def test_a_later_run_that_opens_the_pull_request_has_it_too(ready, text, note):
    says(ready, text)
    ready.servo("import os\nif '--title' in given and not (here / 'once').exists(): (here / 'once').touch(); os.kill(os.getppid(), 9); sys.exit(1)")
    ready.run(code=-9)
    assert ready.events("taken") and not ready.github["pulls"]
    ready.act("raise SystemExit('no second worker')")
    ready.run()
    assert f"\n\n{note}\n\n" in body(ready) and (GOOD in body(ready)) == (text == GOOD) and len(ready.lines()) == 1


def test_a_log_from_before_this_slice(ready):
    says(ready, GOOD)
    ready.servo("import os\nif '--title' in given and not (here / 'once').exists(): (here / 'once').touch(); os.kill(os.getppid(), 9); sys.exit(1)")
    ready.run(code=-9)
    known = ("time", "slice", "what", "try", "cost", "reason", "head", "base", "run", "job", "cap", "until", "place", "model", "void")
    ready.log_path.write_text("".join(json.dumps({k: e[k] for k in known if k in e}) + "\n" for e in ready.log))
    ready.run()
    assert body(ready) == f"{first_line(ready)}\n\n{NONE}\n\n1. It is there." and ready.events("ready")


# 4. What is hidden, and what can't be seen.
def test_paths_and_at_signs_and_what_nobody_can_see(ready):
    text = ("Ask @bob: `/Users/bob/shop/a.py` and /home/bob/x and docs/a.md.\n```\n@dataclass\ncat ~/My/x\n```\n"
            "a\u200bb\u2060c\u00add\ufeffe\u202ef\U000e0041\U000e0042g\x1b[1mh\x00ij k\u00a0l\tm")
    assert shown(ready, text) == ("Ask (at)bob: `(a path)` and (a path) and docs/a.md.\n```\n(at)dataclass\ncat (a path)\n```\n"
                                  "abcdefg[1mhij k l\tm")


def test_half_a_character(ready):
    says(ready, "a\ud800b" + FILLER)
    ready.run()
    whole = body(ready).endswith("\n\nab" + FILLER)
    assert whole  # without the text, as pytest can't print half a character


# 5. What would do something.
@pytest.mark.parametrize("given,wanted", [
    ("a <!-- x --> b", "a < !-- x --> b"), ("<img src=x> </b> <?x?> `<slice>`", "< img src=x> < /b> < ?x?> `< slice>`"),
    ("&#64;bob &commat;bob &#x40;", "& # 64;bob & commat;bob & #x40;"), ("![x](http://e.com/a.png)", "! [x] (http://e.com/a.png)"),
    ("![x][y]\n\n[y]: http://e.com/a.png", "! [x][y]\n\n[y] : http://e.com/a.png"), ("[docs/a.md](http://e.com)", "[docs/a.md] (http://e.com)"),
    ("[//]: # (not for the owner)", "[//] : # (not for the owner)"),
    ("fixes #12, Closes: bob/shop#3", "fixes # 12, Closes: bob/shop# 3"), ("```\nfixes #12\n```", "```\nfixes # 12\n```"),
    ("fix\u200bes #\u200b12", "fixes # 12"), ("resolves GH-12 gh-3", "resolves GH- 12 gh- 3"),
    ("closes https://github.com/bob/shop/issues/12.", "closes https://github.com/bob/shop/issues/ 12."),
    ("see github.com/a/b/pull/3 and /Discussions/4", "see github.com/a/b/pull/ 3 and /Discussions/ 4"),
    ("[skip ci] [CI skip] [no ci] [skip actions] [actions skip]", "[ skip ci] [ CI skip] [ no ci] [ skip actions] [ actions skip]"),
    ("x\nRelease-As: 5.0.0", "x\nRelease-As : 5.0.0"), ("long words before Release-As: 5.0.0", "long words before Release-As : 5.0.0"),
    ("Release-As #v5", "Release-As  #v5"), ("BREAKING CHANGE: x, BREAKING-CHANGE: y", "BREAKING CHANGE : x, BREAKING-CHANGE : y"),
    ("Signed-off-by: Bob", "Signed-off-by : Bob"), ("feat: first", "feat : first"),
    ("x\n\nfeat: more\n\nfix(api)!: less\n \t\n  perf: fast", "x\n\nfeat : more\n\nfix(api)! : less\n\n  perf : fast"),
    ("BEGIN_COMMIT_OVERRIDE x END_COMMIT_OVERRIDE BEGIN_NESTED_COMMIT", "BEGIN_ COMMIT_OVERRIDE x END_ COMMIT_OVERRIDE BEGIN_ NESTED_COMMIT")])
def test_what_would_do_something_is_only_text(ready, given, wanted):
    assert shown(ready, given) == wanted


def test_what_does_nothing_stays(ready):
    same = ("Before: 1. After: 2.\nstatus: done\n# 1. A heading\nif x < 3 and a[0][1] == b[2]: pass - [ ] [x] C# F# #abc !important "
            "GET /pulls/3, https://e.com/a?b=1&c=2, a-b, X-Y, [ci], [skip], HTTP: x")
    assert shown(ready, same) == same.replace("b[2]:", "b[2] :")


# 6. The length.
@pytest.mark.parametrize("text", ["<b" * 40000, "@" * 40000, "\n@" * 40000, "a line of words\n" * 5000], ids=["tags", "at signs", "lines", "words"])
def test_a_long_one_is_cut(ready, text):
    ready.gh("if method in ('POST', 'PATCH') and len((sent or {}).get('body', '')) > 65536: refuse('Body is too long (HTTP 422)')")
    says(ready, "It begins.\n" + text)
    ready.run()
    before, _, after = body(ready).partition(f"\n\n{NOTE}\n\n")
    assert before == first_line(ready) and after.startswith("It begins.\n") and after.endswith("\n(and more)")
    assert 5900 < len(after) <= 6011 and ready.events("ready")


# 7. No usable text.
@pytest.mark.parametrize("text", ["", "Done.", f"\n {'x' * 99} \n", " \n" * 200, None, 7, ["x" * 200]],
                         ids=["empty", "done", "99", "space", "none", "a number", "a list"])
def test_without_one_the_slice_speaks(ready, text):
    ready.plan({"001-01": a_slice(title="A discount").replace("## Acceptance", "Bob gives @all 10% off, see #12.\n\n- Not on `books`.\n\n## Acceptance")})
    says(ready, text, "path = re.search(r'docs/specs/\\S+?\\.md', prompt).group()\n"
                      "write(path, pathlib.Path(path).read_text().replace('Bob gives', 'The worker wants'))\nbuild()")
    ready.run()
    assert body(ready) == f"{first_line(ready)}\n\n{NONE}\n\nBob gives (at)all 10% off, see # 12.\n\n- Not on `books`."
    assert ready.events("ready") and not ready.events("failed") and len(ready.lines()) == 1


def test_a_hundred_characters_are_enough(ready):
    says(ready, "x" * 100)
    ready.run()
    assert body(ready) == f"{first_line(ready)}\n\n{NOTE}\n\n{'x' * 100}"


def test_a_slice_with_nothing_above_its_criteria(ready):
    ready.run()
    assert body(ready) == f"{first_line(ready)}\n\n{NONE}\n\n1. It is there."


# 8. A decision.
@pytest.mark.parametrize("text,note", [
    (GOOD, f"{NOTE}\n\n{GOOD}"),
    ("Stopped.", "The worker left no description. This is how the decision begins:\n\nThe slice wants a second database.")], ids=["text", "none"])
def test_a_stop_says_at_which_decision_and_why(ready, text, note):
    name = "docs/decisions/adr-0007-two-databases.md"
    decision = "---\nstatus: proposed\n---\n\n# ADR-0007: Two databases\n\n## Context\n\nThe slice wants a second database.\n\n## Decision\n\nAllow it.\n"
    says(ready, text, f"write({name!r}, {decision!r}); commit()")
    ready.run()
    link = f"https://github.example/bob/shop/blob/{ready.tip('hopper/001-01')}/{name}"
    assert body(ready) == (f"{first_line(ready)}\n\nThe worker changed no code. It proposes [decision 0007]({link}), which only the owner can accept."
                           f"\n\n{note}")
    assert ready.github["pulls"][0]["labels"] == ["decision"]


# 9. A later try.
@pytest.mark.parametrize("text,note", [("The second one." + FILLER, NOTE), ("Done.", NONE)], ids=["text", "none"])
def test_a_later_try_replaces_it(ready, text, note):
    ready.gh("if 'check-runs' in path and len((here / 'calls.jsonl').read_text().splitlines()) == 1: answer['check_runs'][0]['conclusion'] = 'failure'")
    ready.act(f"if not pathlib.Path('code.py').exists(): build(); say = {GOOD!r}\nelse: write('code.py', 'x = 3'); commit(); say = {text!r}")
    ready.run()
    assert len(ready.lines()) == 2 and body(ready).startswith(f"{first_line(ready, 2)}\n\n{note}\n\n")
    assert "shop total" not in body(ready) and ("The second one." in body(ready)) == (note == NOTE)


def test_an_update_from_main_leaves_it(ready):
    says(ready, GOOD)
    ready.run()
    before, pushed = body(ready), ready.tip("hopper/001-01")
    ready.plan({"other.py": "y = 1\n"})
    ready.gh("if parts[:1] == ['pulls'] and len(parts) == 2 and method == 'GET' and git('merge-base', 'main', pull['head']) != git('rev-parse', 'main'):\n"
             "    answer['mergeable_state'] = 'behind'")
    ready.run()
    assert ready.tip("hopper/001-01") != pushed and body(ready) == before == f"{first_line(ready, commit=pushed)}\n\n{NOTE}\n\n{GOOD}"


# 10. A merge by hopper.
def test_hopper_s_own_merge_keeps_its_short_message(ready):
    ready.setting(merge="auto")
    says(ready, GOOD)
    ready.run()
    sent, = [sent for _, path, sent in ready.github["calls"] if path.endswith("/merge")]
    assert sent["commit_message"] == f"Slice 001-01, {ready.path('001-01')}. Built by hopper, checked and reviewed by servo."
