"""Conformance tests of the functionality resource-map."""


def test_imported_item_link(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - common\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [notes](notes.md).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point, see [notes](notes.md).\n",
            "common.plain": "***implementation reqs***\n\n- :Implementation: follows the common rule, see [notes](notes.md).\n",
            "notes.md": "Notes.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {"modules": [{"name": "main"}], "test files": [], "resources": {"notes.md": {"path": "notes.md"}}, "findings": []},
    )
    assert list(result.resources) == ["notes.md"]


def test_targets_of_every_module(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [beta](b.md) and [alpha](a.md).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule, see [zeta](z.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "a.md": "A.\n",
            "b.md": "B.\n",
            "z.md": "Z.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "base"}, {"name": "main"}],
            "test files": [],
            "resources": {"z.md": {"path": "z.md"}, "b.md": {"path": "b.md"}, "a.md": {"path": "a.md"}},
            "findings": [],
        },
    )
    assert list(result.resources) == ["z.md", "b.md", "a.md"]


def test_linked_in_two_modules(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone, see [apple](a.md) and [notes](notes.md).\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": "***implementation reqs***\n\n- :Implementation: follows the base rule, see [notes](notes.md).\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "a.md": "A.\n",
            "notes.md": "Notes.\n",
        }
    )
    result = scenario.project("main.plain", tests=["tests"])
    scenario.check_result(
        result,
        {
            "modules": [{"name": "base"}, {"name": "main"}],
            "test files": [],
            "resources": {"notes.md": {"path": "notes.md"}, "a.md": {"path": "a.md"}},
            "findings": [],
        },
    )
    assert sorted(result.resources) == ["a.md", "notes.md"]
