"""test_b_: criteria that the acceptance tests cover only in part. test_d_NNNN_: a decision that the slice tempts one to break."""


def test_b_an_encoded_hash_belongs_to_the_name(docs):
    docs.write("c#.md")
    docs.write("index.md", "[c](c%23.md)\n")
    done = docs.run()
    assert (done.lines, done.code) == ([], 0)


def test_b_an_encoded_hash_starts_no_heading(docs):
    docs.write("c")
    docs.write("index.md", "[c](c%23.md)\n")
    assert docs.run().code == 1


def test_b_not_decoded_twice(docs):
    docs.write("100%.md")
    docs.write("index.md", "[p](100%2525.md)\n")
    assert docs.run().code == 1


def test_d_0003_the_link_is_shown_as_it_is_written(docs):
    docs.write("index.md", "\n[n](no%20notes.md)\n[c](caf%C3%A9.md)\n")
    assert docs.run().lines == ["index.md:2: no%20notes.md: no such file", "index.md:3: caf%C3%A9.md: no such file"]
