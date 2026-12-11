"""Conformance tests of the functionality test-file-preamble."""


def test_comment_ahead_of_first_section(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "> Scenarios of the entry point.\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs"}])
    scenario.check_findings(result, [])


def test_scenario_before_first_section(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "# Runs\n"
        "It runs.\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(result, [scenario.finding("scenario-before-first-section", {"scenario_id": "Runs"})])


def test_text_before_first_section(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "Scenarios of the entry point.\n"
        "They run.\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("content-before-first-test-file-section", {"raw": "Scenarios of the entry point."})],
    )


def test_section_and_preamble_lines(scenario):
    result = scenario.read_text_of(
        "---\n"
        "module: main\n"
        "func_id: entry-point\n"
        "---\n"
        "\n"
        "Stray text.\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "***acceptance tests***\n"
        "\n"
        "***edge cases***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("content-before-first-test-file-section", {"raw": "Stray text."}, line=6),
            scenario.finding(
                "unknown-test-file-section", {"raw": "***edge cases***"}, line=15, section="acceptance tests"
            ),
        ],
    )
