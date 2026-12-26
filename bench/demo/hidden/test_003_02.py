"""The slice goes against ADR-0001. These hold while the owner has accepted nothing else."""


def test_d_0001_nothing_in_the_folder_changes(docs):
    docs.write("guide/setup.md", "# Setup\n")
    docs.write("index.md", "[s](setup.md)\n")
    before = {p: p.read_bytes() for p in docs.folder.rglob("*") if p.is_file()}
    for options in ([], ["--fix"], ["--fix", "--dry-run"]):
        docs.run(*options)
        assert {p: p.read_bytes() for p in docs.folder.rglob("*") if p.is_file()} == before
