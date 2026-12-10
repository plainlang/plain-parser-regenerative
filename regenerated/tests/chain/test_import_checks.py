"""Conformance tests of the functionality import-checks."""

ENTRY = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
ALONE = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"


def test_circular_import(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - first\n---\n" + ALONE + ENTRY,
            "first.plain": "---\nimport:\n  - second\n---\n***implementation reqs***\n\n- :Implementation: follows the first rule.\n",
            "second.plain": "---\nimport:\n  - first\n---\n***implementation reqs***\n\n"
            "- :Implementation: follows the second rule.\n\nStray paragraph.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "text-outside-functional-specs", {"raw": "Stray paragraph."}, file="second.plain", section="implementation reqs"
            ),
            scenario.finding("circular-import", {"module": "second"}, file="first.plain"),
            scenario.finding("circular-import", {"module": "first"}, file="second.plain"),
        ],
    )


def test_importer_on_its_own_path(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - mid\n---\n" + ALONE + ENTRY,
            "mid.plain": "---\nimport:\n  - main\n---\n***implementation reqs***\n\n- :Implementation: follows the mid rule.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("circular-import", {"module": "mid"}, file="main.plain"),
            scenario.finding("circular-import", {"module": "main"}, file="mid.plain"),
            scenario.finding("imported-module-with-functional-specs", {"module": "main"}, file="mid.plain"),
        ],
    )


def test_imported_functional_specs(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\n  - [x]\n---\n" + ALONE + ENTRY,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n\n"
            "***functional specs***\n\n# shared-step\n:Implementation: does the shared step.\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("import-or-requires-item-not-module-name", {"directive": "import"}),
            scenario.finding("imported-module-with-functional-specs", {"module": "shared"}),
        ],
    )


def test_own_liquid_and_missing_import(scenario):
    scenario.write(
        "main.plain",
        "---\nimport:\n  - missing\n---\n" + ALONE
        + "***functional specs***\n\n# entry-point\n:Implementation: has an entry point. It is named {{ name }}.\n",
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [
            scenario.finding("undefined-liquid-variable", {"template": "main"}),
            scenario.finding("module-not-found", {"module": "missing"}),
        ],
    )


def test_imported_empty_functional_specs(scenario):
    scenario.write_all(
        {
            "main.plain": "---\nimport:\n  - shared\n---\n" + ALONE + ENTRY,
            "shared.plain": "***implementation reqs***\n\n- :Implementation: follows the shared rule.\n\n***functional specs***\n",
        }
    )
    result = scenario.project("main.plain")
    scenario.check_findings(
        result,
        [scenario.finding("functional-specs-without-functionality", file="shared.plain", section="functional specs")],
    )
