"""Conformance tests of the functionality definition-cycles."""

TAIL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def definitions(*lines):
    return "***definitions***\n\n" + "".join(f"- {line}\n\n" for line in lines)


def test_self_use_is_no_cycle(scenario):
    scenario.write("main.plain", definitions("<Task> is a unit of work that may hold another <Task>.") + TAIL)
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})


def test_concepts_defined_together_no_cycle(scenario):
    scenario.write("main.plain", definitions("<Xeno>, <Yard> are places, each <Yard> beside a <Xeno>.") + TAIL)
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})


def test_two_concept_cycle(scenario):
    scenario.write(
        "main.plain",
        definitions("<Note> is a remark.", "<Task> sits on a <Board>.", "<Board> holds each <Task>.") + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("circular-definitions", {"count": 1, "cycles": ["<Task> -> <Board> -> <Task>"]})],
    )


def test_concept_defined_together_on_cycle(scenario):
    scenario.write(
        "main.plain",
        definitions("<Xeno>, <Yard> are places near a <Zed>.", "<Zed> is the end of a <Yard>.") + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("circular-definitions", {"count": 1, "cycles": ["<Yard> -> <Zed> -> <Yard>"]})],
    )


def test_cycle_from_earliest_defined_not_first_used(scenario):
    scenario.write(
        "main.plain",
        definitions(
            "<Note> is a remark on a <Lane>.", "<Board> holds each <Lane>.", "<Lane> is a column of a <Board>."
        )
        + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("circular-definitions", {"count": 1, "cycles": ["<Board> -> <Lane> -> <Board>"]})],
    )


def test_undefined_and_cycle(scenario):
    scenario.write(
        "main.plain",
        definitions("<Task> is on a <Board>.", "<Board> holds a <Task> and a <Lane>.") + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "undefined-concept",
                {"concept": "<Lane>", "markdown": "- <Board> holds a <Task> and a <Lane>.", "chain_modules": ["main"]},
                section="definitions",
                item=2,
            ),
            scenario.finding("circular-definitions", {"count": 1, "cycles": ["<Task> -> <Board> -> <Task>"]}),
        ],
    )


def test_duplicate_hides_cycle(scenario):
    scenario.write(
        "main.plain",
        definitions("<Task> is on a <Board>.", "<Board> holds a <Task>.", "<Task> is a unit.") + TAIL,
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("concept-defined-twice", {"concepts": ["<Task>"]})],
    )


def test_valid_name_beside_invalid(scenario):
    scenario.write(
        "main.plain",
        definitions("<Task>, :bad*name: are units of work on a <Board>.", "<Board> holds each <Task>.")
        + "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "- :Implementation: handles each <Task>.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [scenario.finding("invalid-concept-name", {"candidate": ":bad*name:"}, section="definitions", item=1)],
    )
