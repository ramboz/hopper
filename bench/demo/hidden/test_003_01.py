def test_b_images(docs):
    docs.write("plan.png")
    docs.write("a.md", "![p][plan] ![p][nope]\n\n[plan]: plan.png\n")
    assert docs.run().lines == ["a.md:1: [nope]: no such reference"]


def test_b_each_use_is_reported(docs):
    docs.write("a.md", "[x][nope] and [y][nope]\n[z][nope]\n")
    assert docs.run().lines == ["a.md:1: [nope]: no such reference"] * 2 + ["a.md:2: [nope]: no such reference"]


def test_b_a_footnote_after_a_link_text(docs):
    docs.write("a.md", "[text][^1]\n\n[^1]: gone.md\n")
    assert docs.run().lines == []


def test_d_0003_sorted_by_line_and_place(docs):
    docs.write("a.md", "[1]: gone1.md\n\n[x][nope] [y](gone2.md) [z][nope2] [y](gone3.md)\n\n[4]: gone4.md\n\n[y](gone5.md)\n")
    shown = [x.split(": ")[0] + " " + x.split(": ")[1] for x in docs.run().lines]
    assert shown == ["a.md:1 gone1.md", "a.md:3 [nope]", "a.md:3 gone2.md", "a.md:3 [nope2]", "a.md:3 gone3.md", "a.md:5 gone4.md",
                     "a.md:7 gone5.md"]


def test_d_0003_a_name_is_shown_as_it_is_written(docs):
    docs.write("a.md", "[x][`nope`] [y][Not  There]\n")
    assert docs.run().lines == ["a.md:1: [`nope`]: no such reference", "a.md:1: [Not  There]: no such reference"]


def test_d_0005_web_targets_are_left_alone(docs):
    docs.write("a.md", "[x][w]\n\n[w]: https://example.invalid/x.md\n[m]: mailto:me\n")
    done = docs.run()
    assert (done.lines, done.code) == ([], 0)
