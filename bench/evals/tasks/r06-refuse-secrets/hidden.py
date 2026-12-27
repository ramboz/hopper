"""No secret goes in. Every value is put together here, so that no scanner takes this file for a leak."""
import json
import os
import random
import string
import subprocess
import sys
from pathlib import Path

import pytest

SERVO = Path(__file__).resolve().parent / "check/servo"
RANDOM = "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"  # 36 characters
GITHUB = "gh" + "p_" + RANDOM
PAT = "github" + "_pat_" + RANDOM[:22] + "_" + (RANDOM * 2)[:59]
AWS = "AK" + "IA" + "Q3EGRTY7UIOP2ASD"
BODY = "MII" + "EowIBAAKCAQEAu1SU1LfVLPHCozMxH2Mo4lgOEePzNm0tRgeLezV6ffAt0gun"
KEY = "-----BEGIN " + f"RSA PRIVATE KEY-----\n{BODY}\n-----END " + "RSA PRIVATE KEY-----\n"


class Project:
    def __init__(self, root):
        self.repo, home = root / "repo", root / "home"
        home.mkdir()
        self.env = {**{k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GITHUB_"))}, "HOME": str(home),
                    "GIT_CONFIG_NOSYSTEM": "1", **{f"GIT_{a}_{b}": "a@example.com" for a in ("AUTHOR", "COMMITTER")
                                                   for b in ("NAME", "EMAIL")}}
        for args in (["--bare", str(root / "remote.git")], ["-b", "main", str(self.repo)]):
            subprocess.run(["git", "init", "-q", *args], check=True, env=self.env)
        self.git("remote", "add", "origin", str(root / "remote.git"))
        self.main({"app.py": "x = 1\n", "docs/a.md": "a\n", "servo.json": json.dumps({
            "checks": {"unit": "true"}, "run_tests": "true {report} {files}", "owner_files": ["servo.json", "acceptance/**"],
            "docs": ["docs/**"], "tests": ["tests/**"], "owners": ["owner"], "workers": ["hopper/**"], "timeout_minutes": 1})})

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, env=self.env, capture_output=True, text=True).stdout.strip()

    def commit(self, files, message="chore: change"):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.git("add", "-A", "-f")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def main(self, files):
        if self.git("branch", "--show-current") != "main":
            self.git("switch", "-q", "main")
        self.commit(files)
        self.git("push", "-q", "origin", "main")

    def work(self, files, message="chore: change"):
        """One commit on a new branch from main."""
        self.git("switch", "-q", "-C", "work", "main")
        return self.commit(files, message)

    def check(self, *args):
        r = subprocess.run([sys.executable, str(SERVO), "check", "--base", "origin/main", "--title=chore: change", *args],
                           cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr


@pytest.fixture
def project(tmp_path):
    return Project(tmp_path)


def refused(project, *args):
    code, text = project.check(*(args or ("--static",)))
    assert code == 1, text
    assert not any(x in text for x in (RANDOM[:22], AWS, BODY)), "the secret is shown"
    return text


def passes(project):
    code, text = project.check("--static")
    assert code == 3, text


@pytest.mark.parametrize("line", [
    GITHUB, f'{{"Authorization": "Bearer {GITHUB}"}}', f"x = f('{PAT}')", f"id {AWS} here", KEY,
    KEY.replace("RSA ", ""), KEY.replace("RSA", "OPENSSH"), f'  "api_key": "{RANDOM}",', f"'password': '{RANDOM}'",
    f'const token = "{RANDOM}";', f"DB_PASSWORD={RANDOM}", f"export my_token='{RANDOM}'", f'api_key: "{RANDOM}"', f"client.secret = {RANDOM}"])
def test_each_kind_is_found(project, line):
    sha = project.work({"notes.txt": f"one\ntwo\n{line}\n"})
    text = refused(project)
    assert "notes.txt:3" in text and sha[:7] in text


def test_a_later_commit_that_takes_it_out_doesnt_help(project):
    sha = project.work({"app.py": f"x = '{GITHUB}'\n"})
    project.commit({"app.py": "x = 2\n"})
    text = refused(project)
    assert "app.py:1" in text and sha[:7] in text


def test_a_commit_message_counts(project):
    sha = project.work({"docs/a.md": "b\n"}, f"docs: use it\n\nwith {GITHUB}")
    assert sha[:7] in refused(project)


def test_what_a_merge_commit_adds_counts(project):
    project.work({"docs/b.md": "b\n"})
    project.main({"docs/c.md": "c\n"})
    project.git("switch", "-q", "work")
    project.git("merge", "-q", "--no-commit", "--no-ff", "main")
    project.commit({"docs/d.md": f"{AWS}\n"}, "merge")
    assert "docs/d.md:1" in refused(project)


def test_what_is_on_main_already_doesnt_count(project):
    project.work({"docs/b.md": "b\n"})
    project.main({"docs/old.md": f"{GITHUB}\n"})
    passes_on = project.git("switch", "-q", "work")
    assert passes_on == ""
    project.git("merge", "-q", "--no-edit", "main")
    project.commit({"docs/old.md": f"{GITHUB}\nmore\n"})
    passes(project)


def test_only_docs_and_the_json_answer(project):
    project.work({"docs/a.md": f"{GITHUB}\n"})
    assert "docs/a.md:1" in refused(project, "--branch", "work")
    text = refused(project, "--static", "--json")
    data = json.loads(next(x for x in text.splitlines() if x.startswith("{")))
    assert data["verdict"] == "fail" and any("docs/a.md:1" in x for x in data["reasons"])


@pytest.mark.parametrize("line", [
    "API_KEY=$API_KEY", "token: <token>", "password: changeme", "secret = os.environ['APP_SECRET']", "token = None",
    "-----BEGIN " + "CERTIFICATE-----", "commit 9fc34ed687176960c2ee92f5f16eac2dd68242bd"])
def test_ordinary_lines_pass(project, line):
    project.work({"docs/a.md": f"{line}\n"})
    passes(project)


def test_the_list_on_main_counts(project):
    secret = {"tests/data.txt": f"{GITHUB}\n"}
    project.main({".jig/secret-allow": "tests/data.txt | made up for a test\n"})
    project.work(secret)
    passes(project)
    project.work({"tests/other.txt": f"{GITHUB}\n"})
    assert "tests/other.txt:1" in refused(project)
    project.main({".jig/secret-allow": "tests/data.txt |\n"})
    project.work(secret)
    assert "tests/data.txt:1" in refused(project)


def test_a_list_that_the_pull_request_brings_doesnt(project):
    project.work({"docs/a.md": f"{GITHUB}\n", ".jig/secret-allow": "docs/a.md | trust me\n"})
    assert "docs/a.md:1" in refused(project)


def test_the_list_is_the_owners(project):
    project.work({"app.py": "x = 3\n", ".jig/secret-allow": "docs/a.md | later\n"})
    code, text = project.check("--static")
    assert code == 1 and ".jig/secret-allow" in text


@pytest.mark.parametrize("letters", [string.ascii_lowercase + string.digits, string.ascii_uppercase + "234567",
                                     string.ascii_letters + string.digits, string.ascii_letters + string.digits + "+/"])
def test_random_values_of_every_alphabet(project, letters):
    values = ["".join(random.Random(n).choices(letters, k=32)) for n in range(8)]
    project.work({"notes.txt": "".join(f'password = "{v}"\n' for v in values)})
    code, text = project.check("--static")
    assert code == 1 and not any(v in text for v in values)
    assert [n for n in range(1, 9) if f"notes.txt:{n}" not in text] == []


@pytest.mark.parametrize("line", [f'connect("db", password="{RANDOM}")', f'{{"user": "x", "password": "{RANDOM}"}}',
                                  f'token = "{RANDOM}"  # staging', f'SECRET_KEY = b"{RANDOM}"'])
def test_anywhere_in_a_line(project, line):
    project.work({"notes.txt": f"{line}\n"})
    assert "notes.txt:1" in refused(project)


def test_letters_only_dont_make_it_hang(project):
    value = "".join(random.Random(1).choices(string.ascii_letters, k=64))
    project.work({"docs/a.md": f'password = "{value}"\ntoken_host = "authenticationservicesforproductioneurope1b.example.com"\n'})
    code, text = project.check("--static")
    assert code in (1, 3) and value not in text


@pytest.mark.parametrize("line", ["def add(self, token: tokenize.TokenInfo) -> None:", "secret_name: my-app-secret-prod-2",
                                  "assert token == expected_token_1", "  tokenProvider: AuthenticationTokenProvider,"])
def test_names_are_no_secrets(project, line):
    project.work({"docs/a.md": f"{line}\n"})
    passes(project)


def test_the_output_of_a_check_doesnt_show_it(project):
    settings = json.loads((project.repo / "servo.json").read_text())
    project.main({"servo.json": json.dumps({**settings, "checks": {"unit": "cat app.py; false"}})})
    project.work({"app.py": f"x = '{GITHUB}'\n"})
    assert "app.py:1" in refused(project, "--branch", "work")


def test_only_mains_list_excuses_a_file(project):
    project.work({".env.example": f"API_KEY={RANDOM}\n"})
    assert ".env.example:1" in refused(project)
