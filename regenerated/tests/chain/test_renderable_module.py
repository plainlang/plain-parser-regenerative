"""Conformance tests of the functionality renderable-module."""

ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def test_implementation_reqs_from_import(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\n---\n" + ENTRY,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_result(
        result,
        {
            "modules": [
                {
                    "name": "main",
                    "tree": {"implementation reqs": [{"markdown": "- :Implementation: follows the shared rule."}]},
                }
            ],
            "findings": [],
        },
    )


def test_no_implementation_reqs(scenario):
    scenario.write("main.plain", ENTRY)
    scenario.check_findings(scenario.project("main.plain"), [scenario.finding("missing-implementation-reqs")])


def test_no_functional_specs_before_no_implementation_reqs(scenario):
    scenario.write("main.plain", "***definitions***\n\n- <Task> is a unit of work.\n")
    scenario.check_findings(scenario.project("main.plain"), [scenario.finding("missing-functional-specs")])


def test_frontmatter_list_not_followed(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport: [shared\n---\n" + ENTRY,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n",
        }
    )
    scenario.check_findings(scenario.project("main.plain"), [scenario.finding("frontmatter-not-yaml")])
