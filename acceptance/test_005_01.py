"""Slice 005-01: what a comment of hopper shows of the owner's computer. Each test reads the comment on a pull request that is stuck."""

from stand_ins import ROOT


def comment(ready, lines):
    """The lines of the comment, if a review found `lines` twice."""
    ready.servo(f"if 'review' in given: code = 1; answer.update(verdict='fail', blockers={lines!r})")
    ready.run()
    pull, = ready.github["pulls"]
    text, = pull["comments"]
    assert pull["labels"] == ["stuck"]
    return text.split("The review found:\n")[1].split("\n```")[0].split("\n")


def shown(ready, pairs):
    assert dict(zip(pairs, comment(ready, list(pairs)))) == pairs


# 1. Below the home folder.
def test_the_home_folder(ready):
    shown(ready, {
        "see ~/.config/x.toml now": "see (a path) now",
        "~/Work/app/a.py:3 fails": "(a path) fails",
        "in ~bob/work/x.py": "in (a path)",
        "PATH=~/bin:x": "PATH=(a path)",
        "cc -I~/include a.c": "cc -I(a path) a.c",
        "about ~5/6 of HEAD~2/x, and ~ alone": "about ~5/6 of HEAD~2/x, and ~ alone",
    })


# 2. The folders.
def test_folders_with_programs(ready):
    shown(ready, {
        "/usr/local/lib/x.py:3 fails": "(a path) fails",
        "in (/usr/local/bin/tool)": "in ((a path))",
        "/opt/homebrew/bin/python3 fails": "(a path) fails",
        "/usr/bin/env and /etc/hosts": "/usr/bin/env and /etc/hosts",
    })


# 3. Right after something else.
def test_right_after_an_option_or_a_line_end(ready):
    shown(ready, {
        "cc -isystem/opt/x/include a.c": "cc -isystem(a path) a.c",
        "ld --prefix/usr/local/x a.o": "ld --prefix(a path) a.o",
        "cc -L/home/bob/lib a.c": "cc -L(a path) a.c",
        r"first\n/srv/x next": r"first\n(a path) next",
        r"first\t/usr/local/x next": r"first\t(a path) next",
    })


# 4. With spaces in it.
def test_a_path_in_quotes_goes_to_the_closing_one(ready):
    shown(ready, {
        "'/Users/bob/My Cool Projects/a.py' is missing": "'(a path)' is missing",
        '"/opt/my tools/x y", line 3': '"(a path)", line 3',
        "`~/My Projects/a.py` and 'docs/a b.md'": "'(a path)' and 'docs/a b.md'",
        "'/Users/bob/x has no end": "'(a path) has no end",
    })


def test_a_space_in_a_path_without_quotes(ready):
    shown(ready, {
        "/Users/bob/My Projects/a.py:3 fails": "(a path) fails",
        "~/My Projects/app two/a.py fails": "(a path) fails",
        r"/Users/bob/My\ Cool\ Projects/a.py fails": "(a path) fails",
        "/Users/bob/x and docs/a.md:3": "(a path) and docs/a.md:3",
        "/Users/bob/x.py docs/a.md:3": "(a path) docs/a.md:3",
        "/Users/bob/x: docs/a.md:3": "(a path) docs/a.md:3",
        "/Users/bob/x, docs/a.md:3": "(a path) docs/a.md:3",
        "cc -I/opt/x -L/home/bob/lib a.c": "cc -I(a path) -L(a path) a.c",
        "/opt/x https://example.com/a": "(a path) https://example.com/a",
        "/opt/x /pulls/3": "(a path) /pulls/3",
    })


# 5. What stays, and what was hidden already.
def test_what_is_no_path_of_this_computer_stays(ready):
    same = ["docs/a.md:3 has no end", "src/home/a.py and lib/usr/local/x.py", "my-app/home/a.py", "./opt/a.py ../tmp/a.py", "GET /pulls/3 and /repos/a/b", "an I/O error",
            "https://github.com/a/b/pull/3", "https://example.com/home/x.html", "https://example.com/-/tmp/x", "http://example.com/~bob/x"]
    shown(ready, dict(zip(same, same)))


def test_what_was_hidden_already_still_is(ready):
    shown(ready, {
        "x/private/tmp/hopabc/clone/y fails": "x(a path) fails",
        "file:///Users/bob/x fails": "file://(a path) fails",
        "http://localhost:3000/fs/Users/bob/x.js fails": "http://localhost:3000/fs(a path) fails",
        "http://localhost/open?file=/home/bob/x fails": "http://localhost/open?file=(a path) fails",
        "/root/x /mnt/x /var/x /tmp/x /private/etc/x /Volumes/x": " ".join(["(a path)"] * 6),
        "ask @bob ```": "ask (at)bob '''",
    })


# 6. It stays small.
def test_the_size():
    lines = [x for path in (ROOT / "hopper").rglob("*.py") for x in path.read_text().splitlines() if x.strip()]
    assert len(lines) <= 1200
