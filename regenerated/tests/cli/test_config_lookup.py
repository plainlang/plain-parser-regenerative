"""Conformance tests of the functionality config-lookup."""

WITH_BASE = "---\nrequires:\n  - base\n---\n"
BASE = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def project_files(scenario):
    return {"proj/main.plain": WITH_BASE + scenario.WELL_FORMED, "lib/base.plain": BASE}


def test_template_dir_from_config(scenario):
    scenario.write_all({**project_files(scenario), "proj/config.yaml": "template-dir: ../lib\n"})
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_config_in_working_directory(scenario):
    scenario.write_all({**project_files(scenario), "config.yaml": "template-dir: lib\n"})
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_entry_directory_is_working_directory(scenario):
    scenario.write_all({**project_files(scenario), "proj/config.yaml": "template-dir: ../lib\n"})
    run = scenario.run("parse", "main.plain", cwd="proj")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_missing_config_not_an_error(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    run = scenario.run("parse", "main.plain", "--config-name", "other.yaml")
    assert (run.code, run.err) == (0, "")


def test_config_in_both_places(scenario):
    scenario.write_all(
        {**project_files(scenario), "proj/config.yaml": "template-dir: ../lib\n", "config.yaml": "{}\n"}
    )
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.out) == (2, b"")
    message = run.err.rstrip("\n")
    assert message.endswith("[config-file-in-two-places]")
    assert "proj" in message and str(scenario.folder) in message


def test_both_places_before_entry(scenario):
    scenario.write_all({"proj/config.yaml": "template-dir: ../lib\n", "config.yaml": "{}\n"})
    run = scenario.run("parse", "proj/missing.plain")
    assert run.code == 2
    assert run.err.rstrip("\n").endswith("[config-file-in-two-places]")
