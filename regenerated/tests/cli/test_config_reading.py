"""Conformance tests of the functionality config-reading."""

WITH_BASE = "---\nrequires:\n  - base\n---\n"
BASE = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def test_other_keys_ignored(scenario):
    scenario.write_all(
        {
            "proj/main.plain": WITH_BASE + scenario.WELL_FORMED,
            "lib/base.plain": BASE,
            "proj/config.yaml": "template_dir: ../lib\nbuild-folder: out\n",
        }
    )
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_empty_config(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "config.yaml": ""})
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.document()["format_version"] == 3


def test_underscore_spelling_wins(scenario):
    scenario.write_all(
        {
            "proj/main.plain": WITH_BASE + scenario.WELL_FORMED,
            "lib/base.plain": BASE,
            "proj/config.yaml": "template_dir: ../lib\ntemplate-dir: ../nowhere\n",
        }
    )
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_absent_underscore_value_reads_hyphen(scenario):
    scenario.write_all(
        {
            "proj/main.plain": WITH_BASE + scenario.WELL_FORMED,
            "lib/base.plain": BASE,
            "proj/config.yaml": 'template_dir: ""\ntemplate-dir: ../lib\n',
        }
    )
    run = scenario.run("parse", "proj/main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]
