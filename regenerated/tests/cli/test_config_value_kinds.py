"""Conformance tests of the functionality config-value-kinds."""


def test_template_dir_list(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "config.yaml": "template-dir: []\n"})
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.out) == (2, b"")
    assert run.err.rstrip("\n").endswith("[config-file-not-readable]")


def test_tests_folder_empty_item(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "config.yaml": 'tests-folder:\n  - tests\n  - ""\n'})
    run = scenario.run("parse", "main.plain")
    assert run.code == 2 and run.err.rstrip("\n").endswith("[config-file-not-readable]")
