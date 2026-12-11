"""Conformance tests of the functionality entry-path."""

BASE = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def test_relative_entry_path(scenario):
    scenario.write_all(
        {
            "proj/main.plain": "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, see [the notes](notes.md).\n",
            "proj/notes.md": "Notes.\n",
            "other/readme.md": "Readme.\n",
        }
    )
    run = scenario.run("parse", "../proj/main.plain", cwd="other")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["main"] and run.document()["resources"] == {"notes.md": "notes.md"}


def test_entry_not_looked_up_in_template_dir(scenario):
    scenario.write_all({"tpl/only.plain": scenario.WELL_FORMED, "proj/readme.md": "Readme.\n"})
    run = scenario.run("parse", "proj/only.plain", "--template-dir", "tpl")
    assert (run.code, run.err) == (1, "")
    (finding,) = run.document()["findings"]
    assert (finding["name"], finding["fields"]["module"], finding["about"]["file"]) == (
        "module-not-found",
        "proj/only.plain",
        "only.plain",
    )


def test_config_name_option(scenario):
    scenario.write_all(
        {
            "proj/main.plain": "---\nrequires:\n  - base\n---\n" + scenario.WELL_FORMED,
            "lib/base.plain": BASE,
            "proj/conf/other.yaml": "template-dir: ../../lib\n",
        }
    )
    run = scenario.run("parse", "proj/main.plain", "--config-name", "conf/other.yaml")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]
    without = scenario.run("parse", "proj/main.plain")
    assert without.code == 1
    (finding,) = without.document()["findings"]
    assert (finding["name"], finding["fields"]["module"]) == ("module-not-found", "base")
