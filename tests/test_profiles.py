import json

from conftest import character, make_config

from striya_plan.config import load_bundle
from striya_plan.profiles import check_profiles, discover_profiles, resolve_script, script_references
from striya_plan.validate import validate


def build_tree(tmp_path, *, scripts=("Grind-N.txt", "Grind-Job.txt"), profiles=None, empty_script=None):
    root = tmp_path / "bot"
    config = root / "config"
    make_config(
        config,
        mode="summer",
        job={"enabled": True, "job_start_hm": "22:00", "return_n_hm": "17:00"},
        characters={"SampleN": character(), "SampleJob": character()},
    )
    (root / "Scripts").mkdir(parents=True)
    for name in scripts:
        (root / "Scripts" / name).write_text("walk 1 1\n", encoding="utf-8")
    if empty_script:
        (root / "Scripts" / empty_script).write_text("", encoding="utf-8")
    for name, payload in (profiles or {}).items():
        (config / name).write_text(json.dumps(payload), encoding="utf-8")
    return root, config


def profile(script: str) -> dict:
    return {"Loop": {"Script": {script: {"Enabled": True}}}}


def test_script_references_are_collected_recursively():
    data = {"Loop": {"Script": {"a.txt": {"Enabled": True}, "b.txt": {}}}, "Town": {"Script": "c.txt"}}
    assert script_references(data) == ("a.txt", "b.txt", "c.txt")


def test_discovery_reads_kind_and_character(tmp_path):
    root, config = build_tree(
        tmp_path,
        profiles={
            "TestServer_SampleN.N.json": profile("Grind-N.txt"),
            "TestServer_SampleN.Job.json": profile("Grind-Job.txt"),
            "TestServer_SampleN.Lamp.json": {},
        },
    )
    profiles = {p.path.name: p for p in discover_profiles(config)}
    assert profiles["TestServer_SampleN.N.json"].kind == "N"
    assert profiles["TestServer_SampleN.Job.json"].kind == "Job"
    assert profiles["TestServer_SampleN.Lamp.json"].kind == "Lamp"
    assert profiles["TestServer_SampleN.N.json"].server == "TestServer"
    assert profiles["TestServer_SampleN.N.json"].character == "SampleN"


def test_invalid_profile_is_flagged(tmp_path):
    root, config = build_tree(tmp_path, profiles={})
    (config / "TestServer_SampleN.N.json").write_text("{broken", encoding="utf-8")
    profile_file = discover_profiles(config)[0]
    assert profile_file.valid is False
    assert profile_file.problem


def test_script_resolution_order(tmp_path):
    root, config = build_tree(tmp_path, scripts=())
    (root / "Scripts").mkdir(exist_ok=True)
    (root / "Scripts" / "InScripts.txt").write_text("x", encoding="utf-8")
    (root / "Town").mkdir(exist_ok=True)
    (root / "Town" / "InTown.txt").write_text("x", encoding="utf-8")
    (root / "AtRoot.txt").write_text("x", encoding="utf-8")
    assert resolve_script(root, "AtRoot.txt").name == "AtRoot.txt"
    assert resolve_script(root, "InScripts.txt").parent.name == "Scripts"
    assert resolve_script(root, "InTown.txt").parent.name == "Town"
    assert resolve_script(root, "inscripts.TXT").parent.name == "Scripts"
    assert resolve_script(root, "Nowhere.txt") is None


def test_missing_script_is_reported(tmp_path):
    root, config = build_tree(tmp_path, profiles={"TestServer_SampleN.N.json": profile("Gone.txt")})
    bundle = load_bundle(config)
    issues = check_profiles(bundle, config, root)
    assert any(issue.code == "PROF004" and "Gone.txt" in issue.message for issue in issues)


def test_empty_script_is_reported(tmp_path):
    root, config = build_tree(
        tmp_path,
        scripts=("Grind-N.txt",),
        empty_script="Empty.txt",
        profiles={"TestServer_SampleN.N.json": profile("Empty.txt")},
    )
    bundle = load_bundle(config)
    issues = check_profiles(bundle, config, root)
    assert any(issue.code == "PROF005" for issue in issues)


def test_missing_n_profile_is_reported(tmp_path):
    root, config = build_tree(tmp_path, profiles={})
    issues = check_profiles(load_bundle(config), config, root)
    assert sum(1 for issue in issues if issue.code == "PROF001") == 2


def test_missing_job_profile_is_reported(tmp_path):
    root, config = build_tree(tmp_path, profiles={"TestServer_SampleN.N.json": profile("Grind-N.txt")})
    issues = check_profiles(load_bundle(config), config, root)
    assert any(issue.code == "PROF002" for issue in issues)


def test_town_scripts_and_lamp_scripts_are_noted(tmp_path):
    root, config = build_tree(tmp_path, profiles={})
    issues = check_profiles(load_bundle(config), config, root)
    assert any(issue.code == "PROF006" for issue in issues)
    assert any(issue.code == "PROF007" for issue in issues)


def test_validate_includes_profile_checks_when_roots_are_given(tmp_path):
    root, config = build_tree(tmp_path, profiles={"TestServer_SampleN.N.json": profile("Gone.txt")})
    issues = validate(load_bundle(config), config_dir=config, bot_root=root)
    assert any(issue.code == "PROF004" for issue in issues)
    plain = validate(load_bundle(config))
    assert not any(issue.code.startswith("PROF") for issue in plain)
