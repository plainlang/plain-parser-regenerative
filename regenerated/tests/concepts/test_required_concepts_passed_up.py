"""Conformance tests of the functionality required-concepts-passed-up."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_required_concept_passed_up(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - middle\n---\n***definitions***\n\n- <Board> is a set of tasks.\n\n" + ALONE + ENTRY,
            "middle.plain": '---\nimport:\n  - shared\nrequired_concepts:\n  - "<Board>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: handles each <Board>.\n",
            "shared.plain": "---\nrequired_concepts:\n  - <Task>\n---\n"
            "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("required-concept-not-defined", {"concepts": ["<Task>"]})],
    )


def test_required_concept_passed_up_without_key(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - middle\n---\n" + ALONE + ENTRY,
            "middle.plain": "---\nimport:\n  - shared\n---\n***implementation reqs***\n\n- :Implementation: follows the middle rule.\n",
            "shared.plain": "---\nrequired_concepts:\n  - <Task>\n---\n"
            "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("required-concept-not-defined", {"concepts": ["<Task>"]})],
    )
