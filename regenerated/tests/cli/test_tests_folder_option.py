"""Conformance tests of the functionality tests-folder-option."""

SECOND = (
    "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# again\nIt runs again.\n\n***acceptance tests***\n"
)


def scenario_ids(run):
    functionality = run.document()["modules"][-1]["tree"]["functional specs"][0]
    return [each["id"] for each in functionality["conformance_tests"]]


def test_folder_option(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "tests/main/entry-point.plain": scenario.TEST_FILE})
    run = scenario.run("parse", "main.plain", "--tests-folder", "tests")
    assert (run.code, run.err) == (0, "")
    document = run.document()
    assert document["test_plain_files"] == {"tests/main/entry-point.plain": {"module": "main", "func_id": "entry-point"}}
    (found,) = document["modules"][0]["tree"]["functional specs"][0]["conformance_tests"]
    assert set(found) == {"id", "text", "linked_resources"} and found["id"] == "runs"


def test_no_folder_reads_none(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "tests/main/entry-point.plain": scenario.TEST_FILE})
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    assert run.document()["test_plain_files"] == {} and scenario_ids(run) == []


def test_folder_from_config(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": scenario.TEST_FILE,
            "config.yaml": "tests-folder: tests\n",
        }
    )
    run = scenario.run("parse", "main.plain")
    assert list(run.document()["test_plain_files"]) == ["tests/main/entry-point.plain"]


def test_folder_list_from_config(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": scenario.TEST_FILE,
            "more/second.plain": SECOND,
            "config.yaml": "tests-folder:\n  - tests\n  - more\n",
        }
    )
    run = scenario.run("parse", "main.plain")
    assert (run.code, run.err) == (0, "")
    assert scenario_ids(run) == ["runs", "again"]


def test_repeated_option(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": scenario.TEST_FILE,
            "more/second.plain": SECOND,
        }
    )
    run = scenario.run("parse", "main.plain", "--tests-folder", "more", "--tests-folder", "tests")
    assert (run.code, run.err) == (0, "")
    assert scenario_ids(run) == ["again", "runs"]


def test_option_replaces_config(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": scenario.TEST_FILE,
            "other/x.plain": SECOND.replace("again", "elsewhere"),
            "config.yaml": "tests-folder: other\n",
        }
    )
    run = scenario.run("parse", "main.plain", "--tests-folder", "tests")
    assert list(run.document()["test_plain_files"]) == ["tests/main/entry-point.plain"]


def test_empty_option_not_given(scenario):
    scenario.write_all({"main.plain": scenario.WELL_FORMED, "tests/main/entry-point.plain": scenario.TEST_FILE})
    run = scenario.run("parse", "main.plain", "--tests-folder", "")
    assert (run.code, run.err) == (0, "")
    assert run.document()["test_plain_files"] == {} and scenario_ids(run) == []
