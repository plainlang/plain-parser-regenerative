"""Conformance tests of the functionality scenario-concepts."""

HEAD = "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"
ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_received_concept_in_scenario(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n" + ALONE + ENTRY,
            "base.plain": '---\nexported_concepts:\n  - "<Task>"\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n'
            "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step for each <Task>.\n",
            "tests/main/entry-point.plain": HEAD + "# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "base"}, {"name": "main"}],
            "test files": [{"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"}],
            "resources": {},
            "findings": [],
        },
    )


def test_undefined_concept_in_scenario(scenario):
    scenario.write_all(
        {
            "main.plain": scenario.WELL_FORMED,
            "tests/main/entry-point.plain": "---\nmodule: main\nfunc_id: entry-point\nowner: someone\n---\n\n"
            "***conformance tests***\n\n# runs\nIt puts each <Task> on a <Shelf>, one <Task> at a time.\n\n"
            "***acceptance tests***\n\n# fails\nIt fails each <Task>.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    file = "tests/main/entry-point.plain"
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "undefined-concept-in-scenario",
                {"concept": "<Task>", "module": "main"},
                file=file,
                section="conformance tests",
                scenario_id="runs",
            ),
            scenario.finding(
                "undefined-concept-in-scenario",
                {"concept": "<Shelf>", "module": "main"},
                file=file,
                section="conformance tests",
                scenario_id="runs",
            ),
            scenario.finding(
                "undefined-concept-in-scenario",
                {"concept": "<Task>", "module": "main"},
                file=file,
                section="acceptance tests",
                scenario_id="fails",
            ),
            scenario.finding("test-file-unknown-frontmatter-key", {"key": "owner"}, file=file),
        ],
    )


def test_concept_of_another_module(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n"
            + ALONE
            + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point that runs each <Task>.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "tests/base/base-step.plain": "---\nmodule: base\nfunc_id: base-step\n---\n\n"
            "***conformance tests***\n\n# runs\nIt runs each <Task>.\n\n***acceptance tests***\n",
            "tests/u.plain": "---\nmodule: main\nfunc_id: nope\n---\n\n***conformance tests***\n\n"
            "# uses\nIt uses each <Gadget>, see [the guide](gone.md).\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "undefined-concept-in-scenario",
                {"concept": "<Task>", "module": "base"},
                file="tests/base/base-step.plain",
                section="conformance tests",
                scenario_id="runs",
            ),
            scenario.finding(
                "test-file-for-missing-functionality",
                {"file": "tests/u.plain", "module": "main", "func_id": "nope"},
                file="tests/u.plain",
            ),
            scenario.finding(
                "undefined-concept-in-scenario",
                {"concept": "<Gadget>", "module": "main"},
                file="tests/u.plain",
                section="conformance tests",
                scenario_id="uses",
            ),
            scenario.finding(
                "link-target-not-found",
                {
                    "target": "gone.md",
                    "directories": scenario.dirs_given,
                    "file": "tests/u.plain",
                    "scenario_id": "uses",
                },
                file="tests/u.plain",
                section="conformance tests",
                scenario_id="uses",
            ),
        ],
    )


def test_no_concept_findings_no_scenario_concepts(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - glossary\n---\n" + ALONE + ENTRY,
            "tests/u.plain": HEAD + "# uses\nIt uses each <Task>.\n\n***acceptance tests***\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_findings(result, [scenario.finding("module-not-found", {"module": "glossary"})])
