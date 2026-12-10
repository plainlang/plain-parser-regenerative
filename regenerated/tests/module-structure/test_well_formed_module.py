"""Conformance tests of the functionality well-formed-module."""


def test_well_formed_module_read(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED)
    scenario.check_result(
        result,
        {
            "name": "main",
            "frontmatter": {},
            "text": scenario.WELL_FORMED,
            "included templates": {},
            "code variables": [],
            "tree": {
                "implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}],
                "functional specs": [
                    {
                        "id": "entry-point",
                        "markdown": ":Implementation: has an entry point.",
                        "linked_resources": [],
                        "conformance_tests": [],
                        "acceptance_tests": [],
                    }
                ],
            },
            "findings": [],
        },
    )
