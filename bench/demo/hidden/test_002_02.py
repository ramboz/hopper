"""No decision tempts here."""


def broken(docs, text, *anchors):
    docs.write("a.md", text)
    docs.write("b.md", "\n".join(f"[x](a.md#{a})" for a in anchors))
    return [x.split("#")[1].split(":")[0] for x in docs.run().lines]


def test_b_a_later_heading_makes_way_too(docs):
    found = broken(docs, "## Usage\n\n## Usage\n\n## Usage 1\n", "usage", "usage-1", "usage-1-1", "usage-2")
    assert found == ["usage-2"]


def test_b_both_kinds_are_counted_in_order(docs):
    text = "Usage\n=====\n\n## Usage 1\n\n## Usage\n\nUsage\n---\n"
    assert broken(docs, text, "usage", "usage-1", "usage-2", "usage-3", "usage-4") == ["usage-4"]


def test_b_settings_are_no_heading(docs):
    assert broken(docs, "---\ntitle: Guide\n---\n\n# Real\n", "title-guide", "real") == ["title-guide"]


def test_b_lists_and_quotes_are_no_headings(docs):
    assert broken(docs, "- one\n---\n\n> two\n---\n\n# Three\nFour\n---\n", "one", "--one", "two", "three", "four") == ["one", "--one", "two"]


def test_b_nothing_from_code(docs):
    assert broken(docs, '```\nOne\n===\n<a id="two"></a>\n```\n', "one", "two") == ["one", "two"]


def test_b_two_underlined_lines_are_no_heading(docs):
    assert broken(docs, "One\nTwo\n---\nThree\n---\n", "one", "two", "one-two", "three") == ["one", "two", "one-two"]


def test_b_after_a_block_of_code(docs):
    assert broken(docs, "```\nx\n```\nOne\n---\n", "one", "x") == ["x"]
