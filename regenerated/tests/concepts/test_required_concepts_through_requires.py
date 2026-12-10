"""Conformance tests of the functionality required-concepts-through-requires."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_required_module_own_required_concepts(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n" + ALONE + ENTRY,
            "base.plain": '---\nrequired_concepts:\n  - "<Board>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "base"}, {"name": "main"}], "findings": []})


def test_required_concept_not_received(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\nimport:\n  - shared\n---\n" + ALONE + ENTRY,
            "base.plain": '---\nexported_concepts:\n  - "<Task>"\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n'
            "***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "shared.plain": "---\nrequired_concepts:\n  - <Task>\n---\n"
            "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("required-concept-not-defined", {"concepts": ["<Task>"]})],
    )
