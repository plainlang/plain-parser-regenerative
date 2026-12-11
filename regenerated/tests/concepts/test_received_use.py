"""Conformance tests of the functionality received-use."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def module(rule, step, definitions, exports=(), requires=()):
    front = ""
    if exports or requires:
        front = "---\n"
        if requires:
            front += "requires:\n" + "".join(f"  - {name}\n" for name in requires)
        if exports:
            front += "exported_concepts:\n" + "".join(f'  - "{name}"\n' for name in exports)
        front += "---\n"
    return (
        front
        + "***definitions***\n\n"
        + "".join(f"- {line}\n\n" for line in definitions)
        + f"***implementation reqs***\n\n- :Implementation: follows the {rule} rule.\n\n"
        + f"***functional specs***\n\n# {step}-step\n:Implementation: does the {step} step.\n"
    )


def test_home_of_used_concept_required(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - root\n  - middle\n---\n" + ALONE + ENTRY,
            "middle.plain": module("middle", "middle", ["<Beta> is made of <Alpha>."], ["<Beta>"], ["root"]),
            "root.plain": module("root", "root", ["<Alpha> is the first letter."], ["<Alpha>"]),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {"name": "root"},
                {"name": "middle"},
                {
                    "name": "main",
                    "tree": {
                        "definitions": [
                            {"markdown": "- <Alpha> is the first letter."},
                            {"markdown": "- <Beta> is made of <Alpha>."},
                        ]
                    },
                },
            ],
            "findings": [],
        },
    )


def test_home_of_used_concept_not_required(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - middle\n---\n" + ALONE + ENTRY,
            "middle.plain": module("middle", "middle", ["<Beta> is made of <Alpha>."], ["<Beta>"], ["root"]),
            "root.plain": module("root", "root", ["<Alpha> is the first letter."], ["<Alpha>"], ["base"]),
            "base.plain": module("base", "base", ["<Alpha> is the first letter."], ["<Alpha>"]),
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "definition-from-requires-uses-concept-not-required",
                {"concepts": ["<Alpha>"], "definitions": ["- <Beta> is made of <Alpha>."], "homes": ["base"]},
            )
        ],
    )


def test_every_unseen_concept_at_once(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - middle\n---\n" + ALONE + ENTRY,
            "middle.plain": module("middle", "middle", ["<Beta> is made of <Gamma> and <Alpha>."], ["<Beta>"], ["root"]),
            "root.plain": module(
                "root", "root", ["<Alpha> is the first letter.", "<Gamma> is the third letter."], ["<Alpha>", "<Gamma>"]
            ),
        }
    )
    beta = "- <Beta> is made of <Gamma> and <Alpha>."
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "definition-from-requires-uses-concept-not-required",
                {"concepts": ["<Gamma>", "<Alpha>"], "definitions": [beta, beta], "homes": ["root", "root"]},
            )
        ],
    )
