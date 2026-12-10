"""Conformance tests of the functionality scenario-merge."""

TEST_FILE = (
    "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"
)


def test_duplicate_across_files(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/a.plain": TEST_FILE,
            "tests/b.plain": "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"
            "# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    about = {"file": "tests/b.plain", "section": "conformance tests", "scenario_id": "runs"}
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "duplicate-scenario-id-across-files",
                {"module": "main", "func_id": "entry-point", "first_file": "tests/a.plain"},
                **about,
            ),
            scenario.finding("undefined-concept-in-scenario", {"concept": "<Task>", "module": "main"}, **about),
        ],
    )


def test_duplicate_across_sections(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/a.plain": TEST_FILE,
            "tests/b.plain": "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"
            "***acceptance tests***\n\n# runs\nIt runs again.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "duplicate-scenario-id-across-files",
                {"module": "main", "func_id": "entry-point", "first_file": "tests/a.plain"},
                file="tests/b.plain",
                section="acceptance tests",
                scenario_id="runs",
            )
        ],
    )
