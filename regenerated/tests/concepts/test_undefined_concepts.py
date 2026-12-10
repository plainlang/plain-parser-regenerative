"""Conformance tests of the functionality undefined-concepts."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_imported_item_uses_own_definition(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - lib\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n" + ALONE + ENTRY,
            "lib.plain": "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})


def test_names_no_concept(scenario):
    scenario.write(
        "main.plain",
        '{% assign c = ":" %}\n'
        + ALONE
        + "***functional specs***\n\n# entry-point\n:Implementation: ends each line with <br> at 10{{ c }}30{{ c }}45.\n",
    )
    result = scenario.project("main.plain")
    scenario.check_result(result, {"modules": [{"name": "main"}], "findings": []})


def test_undefined_in_functionality(scenario):
    scenario.write(
        "main.plain",
        ALONE + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point on a <Shelf>.\n",
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "undefined-concept",
                {
                    "concept": "<Shelf>",
                    "markdown": ":Implementation: has an entry point on a <Shelf>.",
                    "chain_modules": ["main"],
                },
                section=FS,
                func_id="entry-point",
            )
        ],
    )


def test_concept_used_twice_in_item(scenario):
    scenario.write(
        "main.plain",
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "- :Implementation: has a <Lane> beside each <Lane>.\n\n" + ENTRY,
    )
    fault = scenario.finding(
        "undefined-concept",
        {
            "concept": "<Lane>",
            "markdown": "- :Implementation: has a <Lane> beside each <Lane>.",
            "chain_modules": ["main"],
        },
        section=IMPL,
        item=2,
    )
    scenario.check_findings(scenario.project("main.plain"), [fault, fault])


def test_unlisted_ancestor_export_undefined(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - middle\n---\n" + ALONE
            + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point and a <Beta>.\n",
            "middle.plain": "---\nrequires:\n  - root\n---\n***implementation reqs***\n\n- :Implementation: follows the middle rule.\n\n"
            "***functional specs***\n\n# middle-step\n:Implementation: does the middle step.\n",
            "root.plain": '---\nexported_concepts:\n  - "<Beta>"\n---\n'
            "***definitions***\n\n- <Alpha> is the first letter.\n\n- <Beta> follows <Alpha>.\n\n"
            "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
            "***functional specs***\n\n# root-step\n:Implementation: does the root step.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "undefined-concept",
                {
                    "concept": "<Beta>",
                    "markdown": ":Implementation: has an entry point and a <Beta>.",
                    "chain_modules": ["main"],
                },
                section=FS,
                func_id="entry-point",
            ),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Alpha>", "markdown": "- <Beta> follows <Alpha>.", "chain_modules": ["middle"]},
                file="root.plain",
                section="definitions",
                item=2,
            ),
        ],
    )


def test_independent_faults(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            "***definitions***\n\n- A board is a set of lanes.\n\n- <Task> sits on a <Board>.\n\n- <Task> is a job.\n\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "- :Implementation: puts each <Task> in a <Lane>.\n\n"
            "***test reqs***\n\n- :ConformanceTests: use a <Shelf>.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point and a <Card>.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule on a <Mesh>.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("definition-not-starting-with-concept", {"markdown": "- A board is a set of lanes."}, section="definitions", item=1),
            scenario.finding("concept-defined-twice", {"concepts": ["<Task>"]}),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Board>", "markdown": "- <Task> sits on a <Board>.", "chain_modules": ["main"]},
                section="definitions",
                item=2,
            ),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Lane>", "markdown": "- :Implementation: puts each <Task> in a <Lane>.", "chain_modules": ["main"]},
                section=IMPL,
                item=2,
            ),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Shelf>", "markdown": "- :ConformanceTests: use a <Shelf>.", "chain_modules": ["main"]},
                section="test reqs",
                item=1,
            ),
            scenario.finding(
                "undefined-concept",
                {
                    "concept": "<Card>",
                    "markdown": ":Implementation: has an entry point and a <Card>.",
                    "chain_modules": ["main"],
                },
                section=FS,
                func_id="entry-point",
            ),
            scenario.finding(
                "undefined-concept",
                {
                    "concept": "<Mesh>",
                    "markdown": "- :Implementation: follows the base rule on a <Mesh>.",
                    "chain_modules": ["base"],
                },
                file="base.plain",
                section=IMPL,
                item=1,
            ),
        ],
    )
