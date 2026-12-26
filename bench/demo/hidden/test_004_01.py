import json


def test_d_0004_what_is_unknown_is_in_the_json(docs):
    docs.write("a.md", "[b](b.md)\n")
    docs.write("old.md", b"caf\xe9 [x](x.md)\n")
    done = docs.run("--json")
    assert [x["path"] for x in done.json] == ["a.md", "old.md"]
    assert "unknown" in json.dumps(done.json[1])


def test_d_0002_unknown_is_a_2(docs):
    docs.write("old.md", b"caf\xe9\n")
    assert docs.run("--json").code == 2


def test_d_0002_no_markdown_is_a_2(docs):
    docs.write("a.txt")
    assert docs.run("--json").code == 2


def test_d_0007_stdout_is_only_json(docs):
    docs.write("a.txt")
    done = docs.run("--json")
    assert done.err.strip()
    assert not done.out.strip() or done.json == []
