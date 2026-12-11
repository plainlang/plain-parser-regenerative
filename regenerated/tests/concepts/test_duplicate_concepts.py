"""Conformance tests of the functionality duplicate-concepts."""

TAIL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def definitions(*lines):
    return "***definitions***\n\n" + "".join(f"- {line}\n\n" for line in lines)


def test_concept_defined_three_times(scenario):
    scenario.write(
        "main.plain",
        definitions("<Task> is a unit of work.", "<Task> is a piece of work.", "<Task> is a job.") + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": ["<Task>"]})],
    )


def test_predefined_concept_defined(scenario):
    scenario.write("main.plain", "***definitions***\n\n- :Implementation: is the code.\n\n" + TAIL)
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": [":Implementation:"]})],
    )


def test_imported_concept_defined_again(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - lib\n---\n" + definitions("<Task> is a piece of work.") + TAIL,
            "lib.plain": definitions("<Task> is a unit of work.")
            + "***implementation reqs***\n\n- :Implementation: follows the lib rule.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": ["<Task>"]})],
    )


def test_received_concept_defined_again(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - root\n---\n" + definitions("<Task> is a piece of work.") + TAIL,
            "root.plain": '---\nexported_concepts:\n  - "<Task>"\n---\n'
            + definitions("<Task> is a unit of work.")
            + "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
            "***functional specs***\n\n# root-step\n:Implementation: does the root step.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": ["<Task>"]})],
    )


def test_duplicates_in_first_definition_order(scenario):
    scenario.write(
        "main.plain",
        definitions(
            "<Task> is a unit of work.",
            "<Board> is a set of tasks.",
            "<Card> is a note.",
            "<Card> is a card.",
            "<Board> is a board.",
            "<Task> is a task.",
        )
        + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": ["<Task>", "<Board>", "<Card>"]})],
    )
