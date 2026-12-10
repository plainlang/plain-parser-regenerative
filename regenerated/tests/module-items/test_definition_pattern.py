"""Conformance tests of the functionality definition-pattern."""

IMPL = "implementation reqs"
DEFS = "definitions"
ALONE = "- :Implementation: is built from this module alone.\n"
TAIL = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_definition_without_pattern(scenario):
    result = scenario.read_text_of(
        scenario.concepts(
            '{% assign d = "<Lane>" %}\n'
            '{% assign n = "four" %}\n'
            "***definitions***\n"
            "\n"
            "- A board is a set\n"
            "  of lanes, see [notes](notes.md).\n"
            "\n"
            "- Kinds of work:\n"
            "  - <Task> is a unit of work.\n"
            "\n"
            "- <task> is a unit.\n"
            "\n"
            "- {{ d | code_variable }} is one lane of a board.\n"
            "\n"
            "- A board holds {{ n | code_variable }} lanes.\n"
            "\n"
            "***implementation reqs***\n"
            "\n"
        )
        + ALONE
        + "\n"
        + TAIL
    )
    name = "definition-not-starting-with-concept"
    scenario.check_findings(
        result,
        [
            scenario.finding(name, {"markdown": "- A board is a set\n  of lanes, see `[resource]notes`."}, section=DEFS, item=1),
            scenario.finding(name, {"markdown": "- <task> is a unit."}, section=DEFS, item=3),
            scenario.finding(name, {"markdown": "- A board holds four lanes."}, section=DEFS, item=5),
        ],
    )


def test_lines_of_link_and_definition_faults(scenario):
    result = scenario.read_text_of(
        "***definitions***\n"
        "\n"
        "- A board is a set of lanes.\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "  - It reads [notes](https://example.com/notes.md).\n"
        "- It reads one module.\n"
        "\n"
        "  It reads [plan](https://example.com/plan.md).\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "definition-not-starting-with-concept",
                {"markdown": "- A board is a set of lanes."},
                line=3,
                section=DEFS,
                item=1,
            ),
            scenario.finding(
                "link-not-relative",
                {"text": "notes", "target": "https://example.com/notes.md"},
                line=8,
                section=IMPL,
                item=1,
            ),
            scenario.finding(
                "link-not-relative",
                {"text": "plan", "target": "https://example.com/plan.md"},
                line=11,
                section=IMPL,
                item=2,
            ),
        ],
    )
