"""Slice 004-02: one try, from the claim to the draft."""

import json
import os
import shutil
import signal
import time
from pathlib import Path

import pytest
from conftest import HOPPER, a_slice, git

from hopper import worker
from hopper.log import NotStarted, Stop
from hopper.project import read_slice
from hopper.run import Hopper

GH_TOKEN = "gh" + "p_" + "x" * 36


def setting(world, **more):
    world.setting(**more)


def events(world, what):
    return world.events(what)


def failed(world, *words):
    """Both tries failed for these reasons, and nothing left the computer."""
    out = world.run()
    reason = events(world, "failed")[0]["reason"]
    for word in words:
        assert word in reason and word in out
    assert world.tip("hopper/001-01") == world.tip() and not world.github["pulls"]
    return out


# 1. The clone, and `setup`.
def test_the_clone(ready):
    ready.plan({"b": "b"})
    ready.run()
    call = ready.lines()[0]
    main, count = ready.tip(), git("rev-list", "--count", "main", cwd=ready.bare)
    assert call["git"] == {
        "remote": "", "branch --format=%(refname:short)=%(objectname)": f"hopper/001-01={main}\nmain={main}",
        "rev-list --count HEAD": count, "status --short": "", "symbolic-ref HEAD": "refs/heads/hopper/001-01"}
    assert {"b", "servo.json", "docs"} <= set(call["files"])


def test_setup_runs_first_outside_the_walls_and_with_a_clean_environment(ready):
    seen = ready.tmp / "seen"
    setting(ready, setup=f"git symbolic-ref HEAD > {seen}; env >> {seen}; touch made; git config core.hooksPath .husky; "
                         "mkdir .git/hooks; touch .git/hooks/pre-push")
    ready.run(GH_TOKEN=GH_TOKEN, SSH_AUTH_SOCK="/x")
    text = seen.read_text()
    assert text.startswith("refs/heads/main\n") and "GH_TOKEN" not in text and "SSH_AUTH_SOCK" not in text
    assert f"HOME={os.path.expanduser('~')}\n" not in text
    assert "made" in ready.lines()[0]["files"]


@pytest.mark.parametrize("setup", ["echo no such package >&2; exit 3", "sleep 60"])
def test_a_failed_setup_costs_nothing_and_frees_the_slice(ready, setup):
    setting(ready, setup=setup, minutes=0.02)
    out = ready.run(code=2)
    assert "`setup`" in out and ("no such package" in out or "ran out of time" in out)
    assert not ready.claims and not ready.lines() and not events(ready, "start")


def test_a_failed_setup_leaves_the_claim_of_another_computer_alone(ready):
    setting(ready, setup=f"git --git-dir={ready.bare} update-ref refs/heads/hopper/001-01 main; exit 1")
    ready.run(code=2)
    assert ready.claims == ["hopper/001-01"]


# 2. The walls, the plugin, the prompt.
def test_the_worker_starts_through_the_walls(ready):
    setting(ready, max_usd=1.5, hosts=["pypi.org"])
    ready.plan({"AGENTS.md": "x"})
    ready.run(GH_TOKEN=GH_TOKEN)
    call = ready.lines()[0]
    argv, prompt = call["argv"], call["prompt"]
    assert "--restricted" in argv and "GH_TOKEN" not in call["env"]
    assert argv[argv.index("--max-budget-usd") + 1] == "1.50" and argv[argv.index("--model") + 1] == HOPPER["model"]
    assert argv[argv.index("--plugin-dir") + 1] == str(ready.plugin.resolve())
    settings = json.loads(argv[argv.index("--settings") + 1])
    assert settings["sandbox"]["network"]["allowedDomains"] == ["pypi.org"]
    assert prompt.startswith("@CLAUDE.md\n@AGENTS.md\n")
    assert "`build` skill" in prompt and ready.path("001-01") in prompt and "001-01" in prompt


def test_the_prompt_names_only_files_that_exist(ready):
    ready.plan({"CLAUDE.md": None})
    ready.run()
    assert "@" not in ready.lines()[0]["prompt"]


def test_a_link_that_the_first_worker_made_is_not_named_either(ready):
    ready.act("if os.path.islink('CLAUDE.md'): write('x', 'x'); commit()\nelse: os.unlink('CLAUDE.md'); os.symlink('/etc/hosts', 'CLAUDE.md'); build()")
    ready.gh("if 'check-runs' in path: answer['check_runs'][0]['conclusion'] = 'failure'")
    ready.run()
    first, second = ready.lines()
    assert first["prompt"].startswith("@CLAUDE.md") and "@" not in second["prompt"]


def test_a_link_is_not_named_in_the_prompt(ready):
    (ready.seed / "CLAUDE.md").unlink()
    (ready.seed / "CLAUDE.md").symlink_to("/etc/hosts")
    ready.plan({"AGENTS.md": "x"})
    ready.run()
    assert ready.lines()[0]["prompt"].startswith("@AGENTS.md\n") and "CLAUDE.md" not in ready.lines()[0]["prompt"]


def test_no_at_sign_of_others_reaches_the_worker(ready, inside, monkeypatch):
    """Claude Code itself reads the file that `@/a/path` in a prompt names."""
    given = []
    monkeypatch.setattr(worker, "supervise", lambda argv, cwd, env, minutes, text, *_: given.append(text) or (None, "", ""))
    ready.plan({"docs/specs/002-x/slice-01-@secret.md": a_slice(title="@/etc/hosts")})
    hopper = Hopper()
    hopper.project.read()
    piece = next(s for s in hopper.project.slices if s.id == "002-01")
    hopper.plugin = ready.plugin
    assert hopper.claim(piece)
    hopper.log.add("failed", "002-01", 1, reason="FAILED @/etc/hosts\n  | see @~/.ssh/id and a@b")
    hopper.attempt(piece, hopper.log.state("002-01"))
    text = given[0].replace("@CLAUDE.md\n", "", 1)
    assert "@" not in text and "/etc/hosts" in text and "~/.ssh/id" in text


def test_tools_are_passed_on_and_a_wrong_one_starts_nothing(ready):
    setting(ready, tools=["~/no-such-folder-here"])
    assert "tools" in ready.run(code=2)
    assert not ready.claims and not ready.lines()


def test_without_the_plugin_nothing_starts(ready):
    home = ready.tmp / "home"
    home.mkdir()
    for env in ({"HOPPER_JIG": str(ready.tmp / "none")}, {"HOPPER_JIG": "", "HOME": str(home)}):
        assert "jig, version 3" in ready.run(code=2, **env)
    assert not ready.claims and not ready.lines()


def test_the_newest_installed_plugin_is_taken(tmp_path, monkeypatch):
    monkeypatch.delenv("HOPPER_JIG", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    entries = []
    for name, day in (("old", "01"), ("new", "09"), ("older", "00")):
        entries.append({"installPath": str(tmp_path / name), "lastUpdated": f"2026-12-{day}T00:00:00.000Z"})
        (tmp_path / name / ".claude-plugin").mkdir(parents=True)
        (tmp_path / name / ".claude-plugin/plugin.json").write_text('{"name": "jig-lean"}')
    folder = tmp_path / ".claude/plugins"
    folder.mkdir(parents=True)
    (folder / "installed_plugins.json").write_text(json.dumps({"plugins": {"jig-lean@a": entries, "other@a": entries[:1]}}))
    assert worker.find_plugin() == tmp_path / "new"
    (folder / "installed_plugins.json").write_text("{")
    with pytest.raises(Stop, match="jig, version 3"):
        worker.find_plugin()


@pytest.mark.parametrize("act", [
    "print('Error: sandbox required but unavailable', file=sys.stderr); subtype = None; code = 1",
    "say = 'sandbox required: Not logged in'; subtype = 'success'; cost = 0; code = 1"])
def test_a_worker_that_does_not_start_costs_nothing(ready, act):
    ready.act(act)
    assert "sandbox required" in ready.run(code=2)
    assert events(ready, "end")[0]["cost"] == 0 and not events(ready, "failed")
    ready.act("build()")
    ready.run()
    assert "try 1" in ready.github["pulls"][0]["body"] and "refused" not in ready.lines()[-1]["prompt"]


@pytest.mark.parametrize("name", ["gh-broken", "servo", "no-servo"])
def test_a_login_or_program_that_is_missing_is_found_before_anything_is_spent(ready, name):
    env = {}
    if name == "gh-broken":
        (ready.bin / name).touch()
    elif name == "servo":
        (ready.bin / "servo.py").write_text("answer = 'what?'")
    else:
        env = {"HOPPER_SERVO": "/no/servo"}
    assert name[:2] in ready.run(code=2, **env)
    assert not ready.claims and not ready.lines()


# 3. Time and money.
@pytest.mark.skipif(not shutil.which("lsof"), reason="no lsof here")
def test_out_of_time_stops_everything_that_the_worker_started(ready):
    (ready.bin / "lsof").unlink()
    beat = ready.tmp / "beat"
    ready.act(f'''
loop = "while true; do echo x >> {beat}; sleep 0.1; done"
subprocess.Popen(["/bin/sh", "-c", "trap '' TERM; " + loop])
subprocess.Popen(["/bin/sh", "-c", loop], start_new_session=True)  # as Claude Code starts its commands
subprocess.Popen([sys.executable, "-c", "import os, time\\nif os.fork() == 0:\\n os.setsid()\\n if os.fork() == 0:\\n"
                  "  os.execv('/bin/sh', ['sh', '-c', " + repr(loop) + "])\\n time.sleep(3)"])
build()
time.sleep(60)
''')
    setting(ready, minutes=0.04)
    failed(ready, "ran out of time")
    size = beat.stat().st_size
    time.sleep(0.5)
    assert beat.stat().st_size == size
    assert events(ready, "end")[0]["cost"] is None


def test_what_still_runs_after_a_good_end_is_stopped_too(ready):
    beat = ready.tmp / "beat"
    ready.act(f'''
subprocess.Popen(["/bin/sh", "-c", "while true; do echo x >> {beat}; sleep 0.1; done"], start_new_session=True)
time.sleep(1.5)
build()
''')
    ready.run()
    size = beat.stat().st_size
    time.sleep(0.5)
    assert beat.stat().st_size == size


def test_the_cap(ready):
    ready.act("build(); cost, subtype, code = 2.02, 'error_max_budget_usd', 1")
    failed(ready, "reached its cap of $2.00")
    assert events(ready, "end")[0]["cost"] == 2.02


def test_an_error_of_the_worker(ready):
    ready.act("build(); subtype, code, say = 'error_during_execution', 1, 'overloaded'")
    failed(ready, "error", "overloaded")


def test_a_stopped_hopper_stops_its_worker_and_counts_the_cap(ready):
    ready.act("(here / 'pid').write_text(str(os.getpid())); time.sleep(60)")
    run = ready.start("run")
    while not (ready.bin / "pid").exists() or not (ready.bin / "pid").read_text():
        time.sleep(0.05)
        assert run.poll() is None, run.communicate()
    run.send_signal(signal.SIGTERM)
    run.communicate(timeout=20)
    with pytest.raises(ProcessLookupError):
        os.kill(int((ready.bin / "pid").read_text()), 0)
    assert events(ready, "end")[0]["cost"] is None
    assert not Path(ready.lines()[0]["cwd"]).exists()


def test_a_second_signal_does_not_save_the_worker(ready):
    (ready.bin / "lsof").unlink()  # the real one takes a second or more
    ready.act("(here / 'pid').write_text(str(os.getpid())); time.sleep(60)")
    run = ready.start("run")
    while not (ready.bin / "pid").exists() or not (ready.bin / "pid").read_text():
        time.sleep(0.05)
        assert run.poll() is None, run.communicate()
    for _ in range(3):
        run.send_signal(signal.SIGINT)
        time.sleep(0.3)
    run.communicate(timeout=30)
    with pytest.raises(ProcessLookupError):
        os.kill(int((ready.bin / "pid").read_text()), 0)
    assert events(ready, "end") and not Path(ready.lines()[0]["cwd"]).exists()


def test_a_signal_as_the_time_is_up_does_not_save_the_worker(ready):
    ready.act("""(here / 'pid').write_text(str(os.getpid()))
import signal
signal.signal(signal.SIGTERM, lambda *_: os.kill(os.getppid(), signal.SIGTERM))
while True: time.sleep(1)""")
    setting(ready, minutes=0.03)
    ready.start("run").communicate(timeout=60)
    with pytest.raises(ProcessLookupError):
        os.kill(int((ready.bin / "pid").read_text()), 0)


def test_the_time_goes_on_while_the_computer_sleeps(tmp_path, monkeypatch):
    now = time.time
    monkeypatch.setattr(worker.time, "time", lambda: now() + 3600 * (now() > start + 0.5))
    start = now()
    code, _, _ = worker.supervise(["/bin/sleep", "20"], tmp_path, None, 30)
    assert code is None and now() < start + 10


# 4. The clone is hostile. Each trap would write the file `trap` if anything ran it.
TRAP = '''
trap = here / "trap.sh"
trap.write_text("#!/bin/sh\\ntouch %s\\ncat </dev/null\\n" % (here / "trap")); trap.chmod(0o755)
build()
dot = pathlib.Path(".git")
'''
HARMLESS = {
    "hooks": '''(dot / "hooks").mkdir(exist_ok=True)
for name in "post-checkout pre-push reference-transaction post-index-change pre-auto-gc post-update pre-receive update".split():
    (dot / "hooks" / name).symlink_to(trap)''',
    "config": '''with (dot / "config").open("a") as f:
    f.write(f"""[core]\\n fsmonitor = {trap}\\n hooksPath = {here}\\n sshCommand = {trap}\\n alternateRefsCommand = {trap}\\n pager = {trap}
[uploadpack]\\n packObjectsHook = {trap}\\n[filter "x"]\\n clean = {trap}\\n smudge = {trap}\\n process = {trap}
[include]\\n path = {here}/more\\n[extensions]\\n worktreeConfig = true\\n[diff]\\n external = {trap}\\n""")
(dot / "info").mkdir(exist_ok=True)
(dot / "info/attributes").write_text("* filter=x diff=x")
(dot / "config.worktree").write_text(f"[core]\\n fsmonitor = {trap}\\n")''',
    "odd refs": '''sha = git("rev-parse", "HEAD")
for name in (f"--upload-pack={trap.name}", "x y", "a..b", "$(touch trap)", "001-01.lock", "-"):
    (dot / "refs/heads/hopper" / name).write_text(sha + "\\n")
with (dot / "packed-refs").open("a") as f:
    f.write(f"{sha} refs/heads/a..b\\n{sha} refs/heads/hopper/--upload-pack=x\\n")
(dot / "HEAD").write_text("ref: refs/heads/../../../x\\n")''',
    "attributes and gc": '''(dot / "gc.pid").write_text("1")
(dot / "shallow").write_text(git("rev-parse", "HEAD") + "\\n")
(dot / "refs/replace").mkdir()
(dot / "commondir").write_text(str(here))
os.mkfifo(dot / "objects/pack/pack-00.pack")
os.symlink("/", dot / "objects/root")''',
    "closed folders": '''os.chmod(dot / "objects/pack", 0); os.chmod(dot / "refs", 0)''',
    "packed": '''git("pack-refs", "--all"); git("gc", "-q")''',
    "replaced": '''git("replace", "HEAD", "HEAD^"); git("pack-refs", "--all")''',
    "a line that ends in the middle": '''say = "a\\u2028b\\u0085c"
json.dumps = (lambda dumps: lambda x: dumps(x, ensure_ascii=False))(json.dumps)''',
}


@pytest.mark.parametrize("name", HARMLESS)
def test_what_the_worker_left_in_its_git_folder_does_nothing(ready, name):
    ready.act(TRAP + HARMLESS[name])
    ready.run()
    assert len(ready.github["pulls"]) == 1
    assert git("show", "hopper/001-01:code.py", cwd=ready.bare) == "x = 1"
    assert not (ready.bin / "trap").exists()


OUTSIDE = '''
out = here / f"outside{os.getpid()}"
out.mkdir()
def away(name, back=True):
    os.rename(dot / name, out / pathlib.Path(name).name)
    if back:
        os.symlink(out / pathlib.Path(name).name, dot / name)
'''
REFUSED = {
    "alternates": '''away("objects", back=False)
for name in ("info", "pack"):
    (dot / "objects" / name).mkdir(parents=True)
(dot / "objects/info/alternates").write_text(f"{out}/objects\\n")''',
    "a link for .git": '''os.rename(".git", out / "git"); os.symlink(out / "git", ".git")''',
    "a file for .git": '''os.rename(".git", out / "git"); dot.write_text(f"gitdir: {out}/git\\n")''',
    "a link for objects": '''away("objects")''',
    "links in objects": '''for p in list((dot / "objects").glob("??")): away(f"objects/{p.name}")''',
    "a link for refs": '''away("refs")''',
    "a link for the ref": '''away("refs/heads/hopper/001-01")''',
    "a ref with another text": '''(dot / "refs/heads/hopper/001-01").write_text("ref: refs/heads/main\\n")''',
    "a big ref": '''(dot / "refs/heads/hopper/001-01").write_text("a" * 5_000_000)''',
    "a list of refs that makes no sense": '''(dot / "packed-refs").write_text("nonsense\\n")''',
    "a commit from nowhere": '''sha = git("commit-tree", "-m", "x", git("rev-parse", "HEAD^{tree}")); git("reset", "-q", sha)''',
    "a commit that git wouldn't make": '''text = re.sub(" <.*?>", "", git("cat-file", "commit", "HEAD"))
sha = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin", "--literally"], input=text, capture_output=True, text=True).stdout
(dot / "refs/heads/hopper/001-01").write_text(sha)''',
    "a broken object": '''sha = git("rev-parse", "HEAD"); path = dot / "objects" / sha[:2] / sha[2:]; path.chmod(0o644); path.write_bytes(b"x")''',
}


@pytest.mark.parametrize("name", REFUSED)
def test_links_and_objects_from_elsewhere_are_not_taken_over(ready, name):
    ready.act(TRAP + OUTSIDE + REFUSED[name])
    failed(ready)
    assert not (ready.bin / "trap").exists()


# 5. Only commits count.
def test_nothing_committed(ready):
    ready.act("write('code.py', 'x')")
    failed(ready, "nothing was committed")


def test_what_is_not_committed_stays_behind(ready):
    ready.act("build(); write('left.py', 'x')")
    ready.run()
    assert "left.py" not in git("ls-tree", "-r", "--name-only", "hopper/001-01", cwd=ready.bare)


# 6. The look before the push.
@pytest.mark.parametrize("path", [
    ".claude/settings.json", "sub/.claude/skills/x/SKILL.md", ".Claude/x", ".mcp.json", ".github/dependabot.yml", "servo.json", "hopper.json",
    ".claude"])
def test_settings_of_the_tools_are_refused(ready, path):
    ready.act(f"write({path!r}, '{{}}'); build()")
    failed(ready, path)


def test_a_path_that_is_no_text(ready):
    ready.act("""sha = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=b"x", capture_output=True).stdout.strip()
subprocess.run(["git", "update-index", "--index-info"], input=b"100644 " + sha + b"\\t.claude/\\xff\\n", check=True)
git("commit", "-qm", "x")""")
    failed(ready, ".claude/")
    assert len(ready.lines()) == 2


def test_what_servo_refuses_is_the_reason(ready):
    (ready.bin / "servo.py").write_text(
        "if '--title' in given: code = 1; answer.update(verdict='fail', reasons=['FAILED    a secret in code.py', '  | line 1'])")
    failed(ready, "a secret in code.py")
    call = ready.lines("servo-calls.jsonl")[-1]
    assert (call["--base"], call["--branch"], call["--title"]) == (ready.tip(), "hopper/001-01", "feat(x): a discount (001-01)")


@pytest.mark.parametrize("change", ["code = 0", "code = 2", "code = 1", "answer = '{'", "answer = '[]'", "answer['verdict'] = 'unknown'",
                                    "answer['static'] = False", "del answer['claims']", "answer['claims'] = []"])
def test_any_other_answer_of_servo_is_not_fine(ready, change):
    (ready.bin / "servo.py").write_text(f"if '--title' in given: {change}")
    out = ready.run()
    assert "`servo check` gave no clear answer" in out and "001-01: not finished" in out
    assert not ready.github["pulls"] and ready.tip("hopper/001-01") == ready.tip()  # nothing was published
    assert not ready.events("failed", "pr") and len(ready.lines()) == 1


def test_a_slice_that_is_not_set_to_done_has_failed(ready):
    ready.act("write('code.py', 'x'); commit()")
    failed(ready, "`done`")


# 7, 9 and 10. The push, the draft, and what is left.
def test_the_draft(ready):
    out = ready.run()
    pull, = ready.github["pulls"]
    sent = next(sent for method, path, sent in ready.github["calls"] if method == "POST" and path.endswith("/pulls"))
    assert (pull["title"], pull["head"], pull["base"], sent["draft"]) == ("feat(x): a discount (001-01)", "hopper/001-01", "main", True)
    for words in ("001-01", ready.path("001-01"), "try 1", "$0.25", "hopper hasn't checked it" if "hasn't checked" in pull["body"] else "The worker left no description"):
        assert words in pull["body"]
    assert pull["html_url"] in out and pull["labels"] == []
    assert git("rev-parse", "hopper/001-01^", cwd=ready.bare) == ready.tip()
    end, pr = events(ready, "end")[0], events(ready, "pr")[0]
    assert (end["cost"], end["try"], pr["pr"]) == (0.25, 1, pull["html_url"])
    assert events(ready, "taken")[0]["head"] == ready.tip("hopper/001-01")
    assert not Path(ready.lines()[0]["cwd"]).exists()
    sent = json.dumps([c[2] for c in ready.github["calls"]])
    for path in ("/Users", "/private", "/tmp", "/var", str(ready.tmp)):
        assert path not in sent


# As the usual checks for conventional titles want it: a scope, and a subject that begins with a small letter.
@pytest.mark.parametrize("title,wanted", [
    ("Fix the total", "fix(x): the total"), ("fix: the total", "fix(x): the total"), ("Fix: Paths of the owner", "fix(x): paths of the owner"),
    ("Fixed prices", "feat(x): fixed prices"), ("Fix-ups are kept", "fix(x): fix-ups are kept"), ("Fix", "fix(x): fix"),
    ("A discount", "feat(x): a discount"), ("Fix JSON as output", "fix(x): slice: JSON as output"), ("GitHub is asked once", "feat(x): slice: GitHub is asked once"),
    ("S3 as a store", "feat(x): slice: S3 as a store"), ("`Total` is a number", "feat(x): slice: `Total` is a number"), ("Read JSON", "feat(x): read JSON"),
    ("feat: add a total", "feat(x): add a total"), ("Fix!: The total", "fix(x): the total"), ("fix(core): fix the total", "fix(x): the total"),
    ("Docs(readme)!: Explain it", "feat(x): explain it"), ("feat:", "feat(x): feat:"), ("Fix :", "fix(x): fix :"), ("Test::Unit is found", "feat(x): test::Unit is found")])
def test_the_title_of_a_pull_request(inside, title, wanted):
    assert Hopper().title(read_slice("docs/specs/001-x/slice-01-y.md", a_slice(title=title))) == wanted + " (001-01)"


@pytest.mark.parametrize("stopped", [False, True])
def test_a_title_is_no_longer_than_github_takes(inside, stopped):
    def title(text, folder="x"):
        return Hopper().title(read_slice(f"docs/specs/001-{folder}/slice-01-y.md", a_slice(title=text)), stopped)
    begin = "stopped at a decision: " if stopped else "feat(x): "
    fits = "a" * (256 - len(begin) - len(" (001-01)"))
    assert title(fits) == f"{begin}{fits} (001-01)" and len(title(fits)) == 256
    assert title("many words " * 40).endswith("words… (001-01)") or title("many words " * 40).endswith("many… (001-01)")
    for text, folder in (("many words " * 40, "x"), ("b" * 400, "x"), ("many words " * 40, "z" * 230)):
        long = title(text, folder)
        assert 200 < len(long) <= 256 and long.endswith("… (001-01)")


def test_a_long_first_word_is_cut_behind_slice(inside):
    title = Hopper().title(read_slice("docs/specs/001-x/slice-01-y.md", a_slice(title="`" + "b" * 400)))
    assert title.startswith("feat(x): slice: `bbb") and title.endswith("b… (001-01)") and len(title) == 256


def test_the_scope_of_a_title_is_the_specs_folder(world):
    world.plan({"docs/specs/005-leaves-nothing-behind/slice-01-no-paths.md": a_slice(title="Fix paths of the computer")})
    world.run()
    assert world.github["pulls"][0]["title"] == "fix(leaves-nothing-behind): paths of the computer (005-01)"


def test_a_clone_that_resists_is_removed(ready):
    ready.act("build(); write('a/b/c', 'x'); os.symlink('/etc', 'a/etc'); os.chmod('a/b', 0); os.chmod('a', 0o500)")
    ready.run()
    assert not Path(ready.lines()[0]["cwd"]).parent.exists()


def test_a_draft_that_cannot_be_opened_is_no_failed_try(ready):
    ready.act("build(); (here / 'gh-broken').touch()")
    assert "gh auth login" in ready.run(code=2)
    assert not events(ready, "pr") and ready.claims


# 8. Stopped at a decision.
def test_a_stop_at_a_decision(ready):
    ready.act("write('docs/decisions/adr-0007-x.md', '---\\nstatus: proposed\\n---\\n'); commit()")
    ready.run()
    pull, = ready.github["pulls"]
    assert pull["title"] == "stopped at a decision: A discount (001-01)"
    assert pull["labels"] == ["decision"] and pull["draft"]
    assert events(ready, "stopped")[0]["pr"] == pull["html_url"] and not events(ready, "failed")


# The real servo, if $SERVO names it.
@pytest.mark.skipif(not os.environ.get("SERVO"), reason="$SERVO is not set")
@pytest.mark.parametrize("act,words", [
    ("build()", None),
    ("write('docs/decisions/adr-0007-x.md', '---\\nstatus: proposed\\n---\\n'); commit()", None),
    ("write('acceptance/test_a.py', 'x'); build()", "acceptance/test_a.py"),
    ("write('code.py', 'x'); commit()", "has to claim"),
])
def test_with_the_real_servo(ready, act, words):
    ready.act(act)
    ready.env["HOPPER_SERVO"] = os.environ["SERVO"]
    if words:
        failed(ready, words)
    else:
        ready.run()
        assert ("decision" in ready.github["pulls"][0]["title"]) == ("decisions" in act)


def test_what_a_result_says():
    def line(**more):
        return json.dumps({"type": "result", "total_cost_usd": 0.5, "is_error": False, "subtype": "success", **more})
    assert worker.outcome(0, line(), "", 2) == (0.5, None)
    assert worker.outcome(0, "noise\n[]\n" + line(), "", 2) == (0.5, None)
    for cost in ("1", None, True, -1, float("nan")):
        assert worker.outcome(0, line(total_cost_usd=cost), "", 2)[0] is None
    for code, out in ((1, '{"type": "assistant"}'), (-9, "")):
        cost, why = worker.outcome(code, out, "killed", 2)
        assert cost is None and "killed" in why
    with pytest.raises(NotStarted, match="no such model"):
        worker.outcome(1, line(is_error=True, total_cost_usd=0, result="no such model"), "", 2)
