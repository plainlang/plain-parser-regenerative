"""Conformance tests of the functionality directive-shapes."""


def test_empty_value_is_absent(scenario):
    result = scenario.read_text_of(
        "---\nrequires:\nimport: []\nrequired_concepts: \"\"\n---\n" + scenario.WELL_FORMED
    )
    scenario.check_findings(result, [])


def test_text_and_number_values(scenario):
    result = scenario.read_text_of(
        scenario.concepts('---\nrequired_concepts: "<Task>"\nimport: 5\nrequires: [7]\n---\n') + scenario.WELL_FORMED
    )
    scenario.check_findings(result, [])


def test_value_not_a_list(scenario):
    result = scenario.read_text_of("---\nrequires:\n  base: main\n---\n" + scenario.WELL_FORMED)
    scenario.check_findings(result, [scenario.finding("frontmatter-value-not-list", {"directive": "requires"})])


def test_entry_not_text_or_mapping(scenario):
    result = scenario.read_text_of("---\nrequired_concepts:\n  - [a, b]\n---\n" + scenario.WELL_FORMED)
    scenario.check_findings(
        result, [scenario.finding("concept-list-item-not-text-or-mapping", {"directive": "required_concepts"})]
    )


def test_import_entry_not_module_name(scenario):
    result = scenario.read_text_of('---\nimport: ["", [a]]\n---\n' + scenario.WELL_FORMED)
    scenario.check_findings(
        result, [scenario.finding("import-or-requires-item-not-module-name", {"directive": "import"})]
    )


def test_each_faulty_key_reported(scenario):
    result = scenario.read_text_of(
        "---\nrequires:\n  base: main\nexported_concepts:\n  task: main\n---\n" + scenario.WELL_FORMED
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("frontmatter-value-not-list", {"directive": "requires"}),
            scenario.finding("frontmatter-value-not-list", {"directive": "exported_concepts"}),
        ],
    )


def test_shape_fault_and_liquid(scenario):
    result = scenario.read_text_of(
        "---\nexported_concepts:\n  base: main\n---\n" + scenario.WELL_FORMED + "\n{{ missing }}\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("frontmatter-value-not-list", {"directive": "exported_concepts"}),
            scenario.finding("undefined-liquid-variable", {"template": "main"}),
        ],
    )
