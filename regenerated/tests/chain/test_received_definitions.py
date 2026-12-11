"""Conformance tests of the functionality received-definitions."""

ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def exporter(rule, step, definitions, exports=(), requires=()):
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
        + "".join(f"- {line}\n" for line in definitions)
        + f"\n***implementation reqs***\n\n- :Implementation: follows the {rule} rule.\n\n"
        + f"***functional specs***\n\n# {step}-step\n:Implementation: does the {step} step.\n"
    )


def test_ancestor_exports_not_received(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - middle\n---\n" + ALONE + ENTRY,
            "middle.plain": exporter("middle", "middle", ["<Beta> is the second letter."], ["<Beta>"], ["root"]),
            "root.plain": exporter("root", "root", ["<Alpha> is the first letter."], ["<Alpha>"]),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {"name": "root"},
                {"name": "middle"},
                {"name": "main", "tree": {"definitions": [{"markdown": "- <Beta> is the second letter."}]}},
            ],
            "findings": [],
        },
    )


def test_unexported_definition_not_received(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n***definitions***\n\n- <Task> is a unit of work.\n\n" + ALONE + ENTRY,
            "base.plain": exporter("base", "base", ["<Alpha> is the first letter.", "<Mid> is a middle letter."], ["<Mid>"]),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "base",
                    "tree": {
                        "definitions": [
                            {"markdown": "- <Alpha> is the first letter."},
                            {"markdown": "- <Mid> is a middle letter."},
                        ]
                    },
                },
                {
                    "name": "main",
                    "tree": {
                        "definitions": [
                            {"markdown": "- <Task> is a unit of work."},
                            {"markdown": "- <Mid> is a middle letter."},
                        ]
                    },
                },
            ],
            "findings": [],
        },
    )


def test_identical_definition_kept_once(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - root\n---\n***definitions***\n\n- <Alpha> is the first letter.\n\n" + ALONE + ENTRY,
            "root.plain": exporter("root", "root", ["<Alpha> is the first letter."], ["<Alpha>"]),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {"name": "root"},
                {"name": "main", "tree": {"definitions": [{"markdown": "- <Alpha> is the first letter."}]}},
            ],
            "findings": [],
        },
    )
    assert len(result.modules[1]["tree"]["definitions"]) == 1


def test_received_in_export_order(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n***definitions***\n\n- <Zed> is the last letter.\n\n" + ALONE + ENTRY,
            "base.plain": exporter(
                "base", "base", ["<Alpha> is the first letter.", "<Mid> is a middle letter."], ["<Mid>", "<Alpha>"]
            ),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {"name": "base"},
                {
                    "name": "main",
                    "tree": {
                        "definitions": [
                            {"markdown": "- <Zed> is the last letter."},
                            {"markdown": "- <Mid> is a middle letter."},
                            {"markdown": "- <Alpha> is the first letter."},
                        ]
                    },
                },
            ],
            "findings": [],
        },
    )


def test_received_in_requires_list_order(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - zmid\n  - abase\n---\n" + ALONE + ENTRY,
            "zmid.plain": exporter("middle", "middle", ["<Beta> is the second letter."], ["<Beta>"], ["abase"]),
            "abase.plain": exporter("root", "root", ["<Alpha> is the first letter."], ["<Alpha>"]),
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {"name": "abase"},
                {"name": "zmid"},
                {
                    "name": "main",
                    "tree": {
                        "definitions": [
                            {"markdown": "- <Beta> is the second letter."},
                            {"markdown": "- <Alpha> is the first letter."},
                        ]
                    },
                },
            ],
            "findings": [],
        },
    )
