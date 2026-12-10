"""Conformance tests of the functionality template-dir-option."""

WITH_BASE = "---\nrequires:\n  - base\n---\n"
BASE = (
    "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
    "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n"
)


def test_relative_template_dir_option(scenario):
    scenario.write_all({"proj/main.plain": WITH_BASE + scenario.WELL_FORMED, "lib/base.plain": BASE})
    run = scenario.run("parse", "proj/main.plain", "--template-dir", "lib")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]


def test_template_dir_option_wins(scenario):
    scenario.write_all(
        {
            "proj/main.plain": WITH_BASE + scenario.WELL_FORMED,
            "lib/base.plain": BASE,
            "proj/config.yaml": "template_dir: ../lib\n",
        }
    )
    (scenario.folder / "empty").mkdir()
    run = scenario.run("parse", "proj/main.plain", "--template-dir", "empty")
    assert (run.code, run.err) == (1, "")
    (finding,) = run.document()["findings"]
    assert (finding["name"], finding["fields"]["module"]) == ("module-not-found", "base")

    run = scenario.run("parse", "proj/main.plain", "--template-dir", "")
    assert (run.code, run.err) == (0, "")
    assert run.names() == ["base", "main"]

    scenario.write("proj/config.yaml", "template_dir: []\n")
    run = scenario.run("parse", "proj/main.plain", "--template-dir", "empty")
    assert run.code == 2 and run.err.rstrip("\n").endswith("[config-file-not-readable]")
