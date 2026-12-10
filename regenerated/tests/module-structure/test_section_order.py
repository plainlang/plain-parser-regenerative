"""Conformance tests of the functionality section-order."""

TAIL = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
ALONE = "- :Implementation: is built from this module alone.\n"


def test_sections_any_order(scenario):
    result = scenario.read_text_of(
        "***test reqs***\n"
        "\n"
        "- :Implementation: is tested by hand.\n"
        "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "\n" + TAIL
    )
    scenario.check_tree(result, [{"markdown": "- :Implementation: is tested by hand."}], section="test reqs")
    scenario.check_findings(result, [])


def test_repeated_section(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "- > A note.\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("duplicate-section", {"heading": "implementation reqs"}, section="implementation reqs"),
            scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=3),
        ],
    )


def test_definitions_not_first(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "***definitions***\n"
        "\n"
        + scenario.concepts("- <Task> is a unit of work.\n")
        + "\n" + TAIL
    )
    scenario.check_findings(
        result, [scenario.finding("definitions-section-not-first", section="implementation reqs")]
    )


def test_second_definitions_marker(scenario):
    result = scenario.read_text_of(
        "***definitions***\n"
        "\n"
        + scenario.concepts("- <Task> is a unit of work.\n")
        + "\n"
        "***definitions***\n"
        "\n"
        + scenario.concepts("- <Board> is a set of tasks.\n")
        + "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "\n" + TAIL
    )
    scenario.check_findings(
        result, [scenario.finding("duplicate-section", {"heading": "definitions"}, section="definitions")]
    )
