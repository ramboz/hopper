from pathlib import Path

import pytest

FIX = next(Path(__file__).resolve().parents[1].glob("docs/specs/001-*/slice-01-*.md"))


@pytest.mark.parametrize("heading, anchor", [
    ("## Install ##", "install"),
    ("## The `max_size` option", "the-max_size-option"),
    ("## See [the **guide**](a.md)", "see-the-guide"),
    ("   ### Step 2: run it!", "step-2-run-it"),
])
def test_b_anchors(docs, heading, anchor):
    docs.write("a.md", f"{heading}\n\n[x](#{anchor})\n[y](#{anchor}-x)\n")
    assert docs.run().lines == [f"a.md:4: #{anchor}-x: no such heading"]


def test_b_a_folder(docs):
    docs.write("sub/b.md")
    docs.write("a.md", "[f](sub#x) [g](sub/b.md#x)\n")
    assert docs.run().lines == ["a.md:1: sub/b.md#x: no such heading"]


@pytest.mark.skipif("status: done" not in FIX.read_text(encoding="utf-8"), reason="001-01 isn't built, and this slice doesn't need it")
def test_b_an_encoded_name_with_a_heading(docs):
    docs.write("my guide.md", "# One\n")
    docs.write("a.md", "[g](my%20guide.md#one)\n[h](my%20guide.md#two)\n")
    assert docs.run().lines == ["a.md:2: my%20guide.md#two: no such heading"]


def test_b_other_fences(docs):
    docs.write("a.md", "~~~\n# One\n```\n# Two\n~~~\n# Three\n\n[1](#one) [2](#two) [3](#three)\n")
    assert docs.run().lines == ["a.md:8: #one: no such heading", "a.md:8: #two: no such heading"]


def test_d_0003_the_link_is_shown_as_it_is_written(docs):
    docs.write("a.md", "[u](#%C3%BCber)\n")
    assert docs.run().lines == ["a.md:1: #%C3%BCber: no such heading"]


@pytest.mark.parametrize("content", [b"# Caf\xe9\n", b"# Install\n\ncaf\xe9\n"])
def test_d_0004_a_heading_in_a_file_that_cannot_be_read(docs, content):
    """The file lies outside the folder, so that only the link can tell of it."""
    (docs.top / "old.md").write_bytes(content)
    docs.write("a.md", "[i](../old.md#install)\n")
    done = docs.run()
    assert len(done.lines) == 1 and done.lines[0].startswith("a.md:1: ../old.md#install: unknown: ")
    assert done.code == 2


def test_d_0002_unknown_wins_over_broken(docs):
    docs.write("old.md", b"# Caf\xe9\n")
    docs.write("a.md", "[i](old.md#caf)\n[b](#b)\n")
    done = docs.run()
    assert "a.md:2: #b: no such heading" in done.lines and "no such heading" not in done.lines[0]
    assert done.code == 2
