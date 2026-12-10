"""Conformance tests of the functionality config-read-errors."""

WITH_BASE = "---\nrequires:\n  - base\n---\n"
BASE = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)
NOT_READABLE = "[config-file-not-readable]"


def project(scenario, config):
    scenario.write_all(
        {"proj/main.plain": WITH_BASE + scenario.WELL_FORMED, "lib/base.plain": BASE, "proj/config.yaml": config}
    )
    return scenario.run("parse", "proj/main.plain")


def test_config_not_yaml(scenario):
    run = project(scenario, "a: [\n")
    assert (run.code, run.out) == (2, b"")
    assert run.err.rstrip("\n").endswith(NOT_READABLE)


def test_config_not_mapping(scenario):
    run = project(scenario, "- a\n- b\n")
    assert run.code == 2 and run.err.rstrip("\n").endswith(NOT_READABLE)


def test_config_not_utf8(scenario):
    run = project(scenario, b"template-dir: \xff\n")
    assert (run.code, run.out) == (2, b"")
    assert run.err.rstrip("\n").endswith(NOT_READABLE)


def test_duplicate_key(scenario):
    scenario.write_all(
        {"main.plain": scenario.WELL_FORMED, "config.yaml": "template-dir: lib\ntemplate-dir: other\n"}
    )
    run = scenario.run("parse", "main.plain")
    assert run.code == 2 and run.err.rstrip("\n").endswith(NOT_READABLE)


def test_config_before_entry(scenario):
    scenario.write("config.yaml", "a: [\n")
    run = scenario.run("parse", "missing.plain")
    assert run.code == 2 and run.err.rstrip("\n").endswith(NOT_READABLE)
