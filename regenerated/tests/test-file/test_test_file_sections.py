"""Conformance tests of the functionality test-file-sections."""

CONFORMANCE = "conformance tests"
ACCEPTANCE = "acceptance tests"


def test_empty_sections(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER + "\n***conformance tests***   \t\n\n***acceptance tests***\n"
    )
    scenario.check_result(result, {"conformance tests": [], "acceptance tests": []})
    scenario.check_findings(result, [])


def test_invalid_section(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER + "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptence tests***\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("unknown-test-file-section", {"raw": "***acceptence tests***"}, section=CONFORMANCE)],
    )
    scenario.check_part(result, "conformance tests", None)
    scenario.check_part(result, "acceptance tests", None)


def test_duplicate_section(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\n***conformance tests***\n")
    scenario.check_findings(
        result, [scenario.finding("duplicate-test-file-section", {"heading": CONFORMANCE}, section=ACCEPTANCE)]
    )


def test_acceptance_before_conformance(scenario):
    result = scenario.read_text_of(scenario.FRONTMATTER + "\n***acceptance tests***\n\n***conformance tests***\n")
    scenario.check_findings(result, [scenario.finding("test-file-sections-out-of-order")])


def test_missing_acceptance_section(scenario):
    result = scenario.read_text_of(scenario.FRONTMATTER + "\n***conformance tests***\n\n# runs\nIt runs.\n")
    scenario.check_findings(result, [scenario.finding("missing-test-file-section", {"heading": ACCEPTANCE})])


def test_frontmatter_only(scenario):
    result = scenario.read_text_of("---\nmodule: main\nfunc_id: entry-point\n---\n")
    scenario.check_findings(
        result,
        [
            scenario.finding("missing-test-file-section", {"heading": CONFORMANCE}),
            scenario.finding("missing-test-file-section", {"heading": ACCEPTANCE}),
        ],
    )


def test_acceptance_section_only(scenario):
    result = scenario.read_text_of(scenario.FRONTMATTER + "\n***acceptance tests***\n\n# runs\nIt runs.\n")
    scenario.check_findings(result, [scenario.finding("test-file-sections-out-of-order")])
