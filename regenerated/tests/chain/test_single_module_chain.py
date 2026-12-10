"""Conformance tests of the functionality single-module-chain."""


def test_single_module_read(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED)
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {
                        "implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}],
                        "functional specs": [{"id": "entry-point", "markdown": ":Implementation: has an entry point."}],
                    },
                }
            ],
            "findings": [],
        },
    )
    assert [module["name"] for module in result.modules] == ["main"]
