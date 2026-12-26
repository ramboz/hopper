def summed_up(done):
    return next(x for x in done.lines + done.err.splitlines() if " link" in x and " in " in x)


def test_b_what_counts(docs):
    docs.write("b.md")
    docs.write("a.md", "![b](b.md) [x][nope] [y][nope] [z][b]\n[m](mailto:me)\n\n[b]: b.md\n[w]: https://example.com\n")
    assert summed_up(docs.run("--summary")) == "4 links in 2 files, 2 broken"


def test_d_0007_stdout_is_only_for_problems(docs):
    docs.write("a.md", "[a](a.md)\n[b](b.md)\n")
    done = docs.run("--summary")
    assert done.lines == ["a.md:2: b.md: no such file"]
    assert done.err.splitlines() == ["2 links in 1 file, 1 broken"]


def test_d_0004_unknown_is_named_apart(docs):
    docs.write("a.md", "[b](b.md)\n")
    docs.write("old.md", b"caf\xe9\n")
    line = summed_up(docs.run("--summary"))
    assert "1 broken" in line and "unknown" in line


def test_d_0002_the_exit_code_stays(docs):
    docs.write("old.md", b"caf\xe9\n")
    assert docs.run("--summary").code == 2
