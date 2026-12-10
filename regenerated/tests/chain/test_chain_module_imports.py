"""Conformance tests of the functionality chain-module-imports."""


def test_imports_in_every_chain_module(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\nrequires:\n  - base\n---\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": "---\nimport:\n  - shared\n---\n***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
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
                        "implementation reqs": [
                            {"markdown": "- :Implementation: follows the shared rule."},
                            {"markdown": "- :Implementation: follows the base rule."},
                        ]
                    },
                },
                {
                    "name": "main",
                    "tree": {
                        "implementation reqs": [
                            {"markdown": "- :Implementation: follows the shared rule."},
                            {"markdown": "- :Implementation: is built from this module alone."},
                        ]
                    },
                },
            ],
            "findings": [],
        },
    )
