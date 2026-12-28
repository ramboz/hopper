"""Slice 007-08: what becomes of the worker's last message."""

import pytest

from hopper import worker
from hopper.description import beginning, harmless, readable


@pytest.mark.parametrize("given,wanted", [
    ("<x> &amp; #1 [skip ci]", "< x> & amp; # 1 [ skip ci]"), ("Release-As: 1\n\nfeat(a)!: b", "Release-As : 1\n\nfeat(a)! : b"),
    ("if a < 3: status: done, C#", "if a < 3: status: done, C#"), ("@bob in /home/bob/x", "(at)bob in (a path)")])
def test_harmless(given, wanted):
    assert harmless(given) == wanted


def test_readable():
    assert readable(" a\u200b\u00a0b\r\n \t\r\n`c`\x00 ") == "a b\n\n`c`"


def test_the_beginning_is_under_the_first_heading_with_something_under_it():
    text = "---\nstatus: ready\n---\n\n# Title\n\n## Why\n\n```\n# no heading\n```\n\n## Next\n\nmore\n"
    assert beginning(text) == "```\n# no heading\n```"
    assert beginning("# Title\n") == ""


def test_the_last_message():
    assert worker.last_message('{"type": "result", "result": "done"}') == "done"
    assert worker.last_message('{"type": "result", "result": 7}') is None
    assert worker.last_message("") is None


@pytest.mark.parametrize("given, shown", [
    ("docs(<!--): x", "docs(< !--) : x"),
    ("fix(#12): y", "fix(# 12) : y"),
    ("fix(<img src=x>): y", "fix(< img src=x>) : y"),
    ("ci([skip ci]): z", "ci([ skip ci]) : z"),
    ("a\n\nfeat(GH-1)!: z", "a\n\nfeat(GH- 1)! : z"),
    ("fix(Release-As: 5.0.0): y", "fix(Release-As : 5.0.0) : y"),
    ("X-BEGIN_NESTED: y", "X-BEGIN_ NESTED: y"),
    ("X-END_: y", "X-END_ : y"),
])
def test_nothing_that_is_taken_first_shields_what_is_inside(given, shown):
    assert harmless(given) == shown
