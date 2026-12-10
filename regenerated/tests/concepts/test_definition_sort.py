"""Conformance tests of the functionality definition-sort."""

TAIL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def definitions(*lines):
    return "***definitions***\n\n" + "".join(f"- {line}\n\n" for line in lines)


def check_definitions(scenario, result, *expected):
    """The definitions of the entry module are these, a name in angle brackets read as a concept, and no finding."""
    assert result.findings == []
    found = [item["markdown"] for item in result.modules[-1]["tree"]["definitions"]]
    assert found == [scenario.concepts(line) for line in expected]


def test_unrelated_definitions_keep_order(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - middle\n---\n"
            + definitions("<Board> is a set of lanes.", "<Task> is a unit of work.")
            + TAIL,
            "middle.plain": '---\nimport:\n  - shared\nrequired_concepts:\n  - "<Board>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: handles each <Board>.\n",
            "shared.plain": '---\nrequired_concepts:\n  - "<Task>"\n---\n'
            "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n",
        }
    )
    check_definitions(
        scenario, scenario.project("main.plain"), "- <Board> is a set of lanes.", "- <Task> is a unit of work."
    )


def test_later_round_in_release_order(scenario):
    scenario.write(
        "main.plain",
        definitions(
            "<Dock> moors a <Rack>.",
            "<Board> is a set of lanes.",
            "<Task> is a unit of work.",
            "<Lane> holds each <Task>.",
            "<Card> names a <Board>.",
            "<Rack> leans on a <Board>.",
        )
        + TAIL,
    )
    check_definitions(
        scenario,
        scenario.project("main.plain"),
        "- <Board> is a set of lanes.",
        "- <Task> is a unit of work.",
        "- <Card> names a <Board>.",
        "- <Rack> leans on a <Board>.",
        "- <Lane> holds each <Task>.",
        "- <Dock> moors a <Rack>.",
    )


def test_received_definition_sorted_with_own(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - root\n---\n" + definitions("<Board> holds each <Task>.") + TAIL,
            "root.plain": '---\nexported_concepts:\n  - "<Task>"\n---\n'
            + definitions("<Task> is a unit of work.")
            + "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
            "***functional specs***\n\n# root-step\n:Implementation: does the root step.\n",
        }
    )
    check_definitions(
        scenario, scenario.project("main.plain"), "- <Task> is a unit of work.", "- <Board> holds each <Task>."
    )


def test_item_of_two_concepts_at_the_later(scenario):
    scenario.write(
        "main.plain",
        definitions(
            "<Wall> stands in a <Yard>.", "<Vane> turns on a <Quay>.", "<Xeno>, <Yard> are places.", "<Quay> is a landing."
        )
        + TAIL,
    )
    check_definitions(
        scenario,
        scenario.project("main.plain"),
        "- <Quay> is a landing.",
        "- <Xeno>, <Yard> are places.",
        "- <Wall> stands in a <Yard>.",
        "- <Vane> turns on a <Quay>.",
    )


def test_forward_uses_in_reading_order(scenario):
    scenario.write(
        "main.plain",
        definitions(
            "<Board> holds a <Task>, a <Card> and a <Lane>.",
            "<Lane> is a column.",
            "<Card> is a note.",
            "<Task> is a unit of work.",
        )
        + TAIL,
    )
    check_definitions(
        scenario,
        scenario.project("main.plain"),
        "- <Task> is a unit of work.",
        "- <Card> is a note.",
        "- <Lane> is a column.",
        "- <Board> holds a <Task>, a <Card> and a <Lane>.",
    )
