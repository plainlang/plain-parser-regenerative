"""Conformance tests of the functionality concept-check-reach."""


def test_imported_item_undefined(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - parts/lib\nrequires:\n  - base\n---\n"
            "***definitions***\n\n- <Task> is a unit of work.\n\n"
            "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "base.plain": "---\nimport:\n  - parts/lib\n---\n***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "parts/lib.plain": "***implementation reqs***\n\n- :Implementation: puts each <Task> in a <Lane>.\n",
        }
    )
    markdown = "- :Implementation: puts each <Task> in a <Lane>."
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "undefined-concept",
                {"concept": "<Task>", "markdown": markdown, "chain_modules": ["base"]},
                file="parts/lib.plain",
                section="implementation reqs",
                item=1,
            ),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Lane>", "markdown": markdown, "chain_modules": ["base", "main"]},
                file="parts/lib.plain",
                section="implementation reqs",
                item=1,
            ),
        ],
    )


def test_unmergeable_import_hides(scenario):
    scenario.write_all(
        {
            "main.plain": '---\nimport:\n  - glossary\n  - lib\nrequires:\n  - base\nexported_concepts:\n  - "<Task>"\n---\n'
            "***functional specs***\n\n# entry-point\n:Implementation: handles each <Task>.\n",
            "base.plain": "---\nimport:\n  - lib\n---\n***implementation reqs***\n\n- :Implementation: follows the base rule.\n\n"
            "***functional specs***\n\n# base-step\n:Implementation: does the base step.\n",
            "lib.plain": "***test reqs***\n\n- :ConformanceTests: check each <Lane>.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding("module-not-found", {"module": "glossary"}),
            scenario.finding(
                "undefined-concept",
                {"concept": "<Lane>", "markdown": "- :ConformanceTests: check each <Lane>.", "chain_modules": ["base"]},
                file="lib.plain",
                section="test reqs",
                item=1,
            ),
        ],
    )


def test_requires_walk_fault_hides(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nrequires:\n  - mid\n  - side\n---\n"
            "***implementation reqs***\n\n- :Implementation: handles each <Task>.\n\n"
            "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n",
            "mid.plain": '---\nrequires:\n  - root\nexported_concepts:\n  - "<Task>"\n---\n'
            "***definitions***\n\n- <Task> is a unit of work.\n\n"
            "***implementation reqs***\n\n- :Implementation: follows the mid rule.\n\n"
            "***functional specs***\n\n# mid-step\n:Implementation: does the mid step.\n",
            "side.plain": "***implementation reqs***\n\n- :Implementation: handles each <Taks>.\n\n"
            "***functional specs***\n\n# side-step\n:Implementation: does the side step.\n",
            "root.plain": "***implementation reqs***\n\n- :Implementation: follows the root rule.\n\n"
            "# stray-heading\n:Implementation: is stray.\n",
        }
    )
    scenario.check_findings(
        scenario.project("main.plain"),
        [
            scenario.finding(
                "heading-outside-functional-specs",
                {"raw": "stray-heading"},
                file="root.plain",
                section="implementation reqs",
            ),
            scenario.finding(
                "text-outside-functional-specs",
                {"raw": ":Implementation: is stray."},
                file="root.plain",
                section="implementation reqs",
            ),
            scenario.finding("required-modules-not-in-one-line", {"module": "side"}),
        ],
    )
