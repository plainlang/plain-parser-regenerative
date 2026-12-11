"""Conformance tests of the functionality scenario-headings."""

CONFORMANCE = "conformance tests"
ACCEPTANCE = "acceptance tests"


def test_one_scenario_read(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED.replace("# runs\n", "# runs  \t\n"))
    scenario.check_result(result, {"conformance tests": [{"id": "runs"}], "acceptance tests": []})
    scenario.check_findings(result, [])


def test_duplicate_in_file(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n# runs\nIt runs.\n\n***acceptance tests***\n\n# runs\nIt runs again.\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("duplicate-scenario-id", {"scenario_id": "runs"}, section=ACCEPTANCE, scenario_id="runs")],
    )


def test_text_before_first_heading(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "## runs\n"
        "It runs.\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "***acceptance tests***\n"
        "\n"
        " # walks\n"
        "It walks.\n"
        "# walks\n"
        "It walks.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("content-before-first-scenario", {"heading": CONFORMANCE, "raw": "## runs"}, section=CONFORMANCE),
            scenario.finding("content-before-first-scenario", {"heading": ACCEPTANCE, "raw": " # walks"}, section=ACCEPTANCE),
        ],
    )


def test_bare_hash_heading(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "#\n"
        "It runs.\n"
        "\n"
        "# Walks\n"
        "It walks.\n"
        "\n"
        "# Walks\n"
        "It walks again.\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("invalid-scenario-id", {"raw": ""}, section=CONFORMANCE),
            scenario.finding("invalid-scenario-id", {"raw": "Walks"}, section=CONFORMANCE),
            scenario.finding("invalid-scenario-id", {"raw": "Walks"}, section=CONFORMANCE),
        ],
    )
