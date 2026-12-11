"""Conformance tests of the functionality test-file-liquid."""


def test_liquid_writes_scenarios(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "{% for step in (1..2) %}\n"
        "# step-{{ step }}\n"
        "It runs step {{ step }}.\n"
        "{% endfor %}\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "step-1"}, {"id": "step-2"}])
    scenario.check_findings(result, [])


def test_include_from_entry_directory(scenario):
    scenario.write("steps.txt", "# runs\nIt runs every step.\n")
    result = scenario.read_text_of(
        scenario.FRONTMATTER + '\n***conformance tests***\n\n{% include "steps.txt" %}\n\n***acceptance tests***\n'
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs"}])
    scenario.check_findings(result, [])


def test_raw_block_kept_literal(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n# runs\nIt prints {% raw %}{{ name }}{% endraw %}.\n\n***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs", "text": "It prints {{ name }}."}])
    scenario.check_findings(result, [])


def test_undefined_variable_names_file(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER + "\n***conformance tests***\n\n# runs\nIt prints {{ name }}.\n\n***acceptance tests***\n"
    )
    scenario.check_findings(
        result, [scenario.finding("undefined-liquid-variable", {"template": scenario.ENTRY})]
    )
    scenario.check_part(result, "conformance tests", None)
    scenario.check_part(result, "acceptance tests", None)


def test_include_not_found(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER + '\n***conformance tests***\n\n# runs\n{% include "steps.txt" %}\n\n***acceptance tests***\n'
    )
    scenario.check_findings(result, [scenario.finding("included-template-not-found", {"template": "steps.txt"})])


def test_header_fault_and_liquid_fault(scenario):
    result = scenario.read_text_of(
        "---\n"
        "module: main\n"
        "func_id: entry-point\n"
        "owner: ana\n"
        "---\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs {{ nothing }}.\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-file-unknown-frontmatter-key", {"key": "owner"}),
            scenario.finding("undefined-liquid-variable", {"template": scenario.ENTRY}),
        ],
    )


def test_liquid_before_lines(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\nStray {{ nothing }}.\n\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n"
    )
    scenario.check_findings(
        result, [scenario.finding("undefined-liquid-variable", {"template": scenario.ENTRY})]
    )
