"""Conformance tests of the functionality elementary-cycles."""

TAIL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_cycles_ordered_from_earliest_concept(scenario):
    scenario.write(
        "main.plain",
        "***definitions***\n\n"
        "- <Board> holds a <Lane>.\n\n"
        "- <Lane>, <Card> hold a <Task>.\n\n"
        "- <Task> sits on a <Card> on a <Board>.\n\n" + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "circular-definitions",
                {"count": 2, "cycles": ["<Board> -> <Lane> -> <Task> -> <Board>", "<Card> -> <Task> -> <Card>"]},
            )
        ],
    )
