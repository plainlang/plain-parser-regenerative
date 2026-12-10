"""Conformance tests of the functionality concept-list-entries."""

BODY = (
    "***definitions***\n"
    "\n"
    "- <Task>, <Job>, <Board> are kinds of work.\n"
    "\n"
    "***implementation reqs***\n"
    "\n"
    "- :Implementation: is built from this module alone.\n"
    "\n"
    "***functional specs***\n"
    "\n"
    "# entry-point\n"
    ":Implementation: has an entry point.\n"
)


def test_entries_not_one_concept(scenario):
    result = scenario.read_text_of(
        scenario.concepts(
            "---\n"
            "exported_concepts:\n"
            '  - "<Task> the task"\n'
            "  - Task\n"
            '  - "<Task>"\n'
            '  - {"<Task>": x, "<Job>": y}\n'
            '  - "<task>"\n'
            '  - ":Task,Job:"\n'
            "required_concepts:\n"
            '  - "<Board>": the board\n'
            "  - <Job>\n"
            "  - {}\n"
            "  - |\n"
            "    <Job>\n"
            "  - [one]\n"
            "---\n" + BODY
        )
    )
    name = "concept-list-item-not-one-concept"
    exported, required = "exported_concepts", "required_concepts"
    scenario.check_findings(
        result,
        [
            scenario.finding(name, {"directive": exported, "entry": "- :Task: the task"}),
            scenario.finding(name, {"directive": exported, "entry": "- Task"}),
            scenario.finding(name, {"directive": exported, "entry": "- :Task:: x"}),
            scenario.finding(name, {"directive": exported, "entry": "- <task>"}),
            scenario.finding(name, {"directive": exported, "entry": "- :Task,Job:"}),
            scenario.finding(name, {"directive": required, "entry": "- :Board:: the board"}),
            scenario.finding(name, {"directive": required, "entry": ""}),
            scenario.finding(name, {"directive": required, "entry": "- :Job:\n"}),
            scenario.finding("concept-list-item-not-text-or-mapping", {"directive": required}),
        ],
    )


def test_structure_fault_hides_links(scenario):
    result = scenario.read_text_of(
        scenario.concepts(
            "---\n"
            "exported_concepts:\n"
            '  - "<Task> the task"\n'
            "---\n"
            "***definitions***\n"
            "\n"
            "- A board is a set of lanes.\n"
            "\n"
            "***implementation reqs***\n"
            "\n"
            "- :Implementation: is built from this module alone.\n"
            "- See [notes](https://example.com/notes.md).\n"
            "\n"
            "***functional specs***\n"
            "\n"
            "# entry-point\n"
            ":Implementation: has an entry point.\n"
            "\n"
            "***notes***\n"
        )
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("unknown-section", {"heading": "notes"}, section="functional specs"),
            scenario.finding(
                "concept-list-item-not-one-concept", {"directive": "exported_concepts", "entry": "- :Task: the task"}
            ),
        ],
    )
