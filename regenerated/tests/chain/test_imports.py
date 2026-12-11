"""Conformance tests of the functionality imports."""

ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_imports_merged_once(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - first\n  - second\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n" + ENTRY,
            "first.plain": "---\nimport:\n  - shared\n---\n***implementation reqs***\n\n- :Implementation: follows the first rule.\n",
            "second.plain": "---\nimport:\n  - shared\n---\n***implementation reqs***\n\n- :Implementation: follows the second rule.\n",
            "shared.plain": "---\nrequires:\n  - gone\n---\n***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {
                        "implementation reqs": [
                            {"markdown": "- :Implementation: follows the shared rule."},
                            {"markdown": "- :Implementation: follows the first rule."},
                            {"markdown": "- :Implementation: follows the second rule."},
                            {"markdown": "- :Implementation: is built from this module alone."},
                        ]
                    },
                }
            ],
            "findings": [],
        },
    )
    assert [module["name"] for module in result.modules] == ["main"]
