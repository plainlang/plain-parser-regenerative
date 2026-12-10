"""Conformance tests of the functionality project-result."""


def test_whole_result_shape(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {"modules": [{"name": "main"}], "test files": [], "resources": {}, "findings": []},
        exact=True,
    )


def test_entry_without_tree(scenario):
    scenario.write(
        "main.plain",
        '---\nexported_concepts:\n  - "<Board>"\n---\n'
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\nStray paragraph.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "text-outside-functional-specs", {"raw": "Stray paragraph."}, section="implementation reqs"
            )
        ],
    )
    assert result.modules == [{"name": "main"}]
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": result.findings}, exact=True)
