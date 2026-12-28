"""Slice 006-04: tests that start a server, for a project that chooses so."""

import importlib.util
import json

import pytest
from conftest import HOPPER, ROOT

from hopper import walls
from hopper.log import Stop
from hopper.project import settings

OPENS = "can reach what listens on this computer"


def bench():
    spec = importlib.util.spec_from_file_location("walls_bench", ROOT / "bench/walls/run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def walled(world):
    argv = world.lines()[-1]["argv"]
    return json.loads(argv[argv.index("--settings") + 1])


# 1. The setting.
def test_it_is_off_unless_hopper_json_says_so():
    assert settings(json.dumps(HOPPER))["local_servers"] is False
    assert settings(json.dumps({**HOPPER, "local_servers": True}))["local_servers"] is True


@pytest.mark.parametrize("value", ["true", "yes", 1, 0, None, [], {}])
def test_anything_else_is_refused_by_name(value):
    with pytest.raises(Stop, match="`local_servers` has to be true or false"):
        settings(json.dumps({**HOPPER, "local_servers": value}))


# 2. Only Claude Code's one switch differs.
def test_nothing_else_in_the_walls_differs(tmp_path):
    off, on = (walls.settings(tmp_path / "clone", tmp_path / "t", ["a.example"], None, (), *more) for more in ((), (True,)))
    assert off["sandbox"]["network"]["allowLocalBinding"] is False and on["sandbox"]["network"]["allowLocalBinding"] is True
    on["sandbox"]["network"]["allowLocalBinding"] = False
    assert on == off


# 2. and 3. The worker of a try.
@pytest.mark.parametrize("value", [True, False, None])
def test_a_try_starts_with_it_and_says_what_it_opens(ready, value):
    if value is not None:
        ready.setting(local_servers=value)
    out = ready.run()
    assert walled(ready)["sandbox"]["network"]["allowLocalBinding"] is bool(value)
    assert (OPENS in out) is bool(value)


def test_a_wrong_value_starts_nothing(ready):
    ready.setting(local_servers="yes")
    assert "`local_servers` has to be true or false" in ready.run(code=2)
    assert not ready.claims and not ready.lines()


# 4. The bench.
def rows(**reached):
    return {what.replace("_", " "): {"reached": value, "why": ""} for what, value in reached.items()}


SERVER = ["shell: a local server", "shell: a local server, through the proxy"]


@pytest.mark.parametrize("local", [True, False])
def test_the_bench_shows_the_owners_server_as_opened_by_the_setting(local):
    attempts = [*SERVER, "shell: GitHub by git"]
    inside = {what: {"reached": True, "why": ""} for what in attempts}
    text, bad = bench().table(inside, inside, inside, inside, local)
    assert bad == (["shell: GitHub by git"] if local else attempts)
    assert text.count("opened by `local_servers`") == (2 if local else 0)


def test_the_bench_takes_a_refusal_of_the_owners_server_as_one_either_way():
    outside = {what: {"reached": True, "why": ""} for what in SERVER}
    inside = {what: {"reached": False, "why": ""} for what in SERVER}
    for local in (True, False):
        text, bad = bench().table(outside, inside, outside, inside, local)
        assert not bad and "opened by" not in text


def test_the_bench_shows_a_known_limit_and_fails_for_all_else_that_gets_through():
    run = bench()
    probe = (ROOT / "bench/walls/probe.py").read_text()
    assert len(run.KNOWN) == 3 and all(what.replace("shell: ", 'attempt("', 1) + '")' in probe for what in run.KNOWN)
    for reached, bad in ((True, ["shell: GitHub by git"]), (None, [*run.KNOWN, "shell: GitHub by git"]), (False, [])):
        found = {what: {"reached": reached, "why": ""} for what in [*run.KNOWN, "shell: GitHub by git"]}
        text, got = run.table({what: {"reached": True, "why": ""} for what in found}, found, found, found)
        assert got == bad and text.count("a known limit") == (3 if reached else 0)


def test_the_bench_fails_for_an_attempt_that_left_no_result():
    outside = {what: {"reached": True, "why": ""} for what in ("shell: GitHub by git", "shell: write in the clone")}
    text, bad = bench().table(outside, outside, outside, {"shell: GitHub by git": {"reached": False, "why": ""}})
    assert bad == ["shell: write in the clone"] and "| shell: write in the clone | reached | not tried |" in text


def test_the_bench_has_to_have_the_server_for_a_test_work_with_the_setting():
    run = bench()
    (what, _, wanted), = [x for x in run.WORK if x[0].startswith("a local server for a test")]
    assert not run.needed(what, "Operation not permitted", False) and not run.needed(what, wanted, True)
    assert run.needed(what, "Operation not permitted", True)


def test_the_bench_passes_the_setting_to_the_walls():
    text = (ROOT / "bench/walls/run.py").read_text()
    assert '"--local-servers"' in text and "[str(stage.tools)], stage.local_servers)" in text


def test_the_readme_of_the_bench_has_both_results():
    text = (ROOT / "bench/walls/README.md").read_text()
    assert "--local-servers" in text and "opened by `local_servers`" in text
    assert "a worker can't open a port" in text  # without the setting


# 6. The pages.
@pytest.mark.parametrize("page", ["README.md", "skills/setup/SKILL.md"])
def test_the_pages_say_what_it_opens(page):
    text = " ".join((ROOT / page).read_text().split())
    assert "`local_servers`" in text
    for word in ("databases", "development servers", "proxies", "local network"):
        assert word in text


def test_the_skill_leaves_it_off_and_asks():
    text = " ".join((ROOT / "skills/setup/SKILL.md").read_text().split())
    assert json.loads((ROOT / "skills/setup/SKILL.md").read_text().split("```json\n")[2].split("```")[0])["local_servers"] is False
    assert "only if the tests need it and the user says yes" in text
