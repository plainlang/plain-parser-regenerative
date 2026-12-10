"""Conformance tests of the functionality conformance-script."""

NO_TESTS_FOLDER = "[conformance-script-without-tests-folder]"


def test_script_with_test_files(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": scenario.TEST_FILE,
            "config.yaml": "conformance-tests-script: run.sh\ntests-folder: tests\n",
        }
    )
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.document()["format_version"] == 3 and "findings" not in run.document()


def test_functionality_without_test_file(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "config.yaml": "conformance-tests-script: run.sh\n"})
    (scenario.folder / "empty").mkdir()
    run = scenario.run("parse", "main.plain", "--tests-folder", "empty")
    assert (run.code, run.err) == (1, "")
    (finding,) = run.document()["findings"]
    assert finding["name"] == "functionality-without-test-file"
    assert (finding["about"]["file"], finding["about"]["func_id"]) == ("main.plain", "entry-point")
    assert finding["message"] == (
        "Functionality main:entry-point has no test plain file. Add one, by convention "
        "tests/main/entry-point.plain, with the add-test-scenarios skill."
    )


def test_script_without_tests_folder(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "config.yaml": "conformance-tests-script: run.sh\n"})
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.out) == (2, b"")
    assert run.err.rstrip("\n").endswith(NO_TESTS_FOLDER)


def test_empty_tests_folder_is_none(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "config.yaml": 'conformance-tests-script: run.sh\ntests-folder: ""\n',
        }
    )
    run = scenario.run("check", "main.plain")
    assert run.code == 2 and run.err.rstrip("\n").endswith(NO_TESTS_FOLDER)


def test_script_without_tests_folder_before_entry(scenario):
    scenario.write("config.yaml", "conformance-tests-script: run.sh\n")
    run = scenario.run("parse", "missing.plain")
    assert run.code == 2 and run.err.rstrip("\n").endswith(NO_TESTS_FOLDER)
