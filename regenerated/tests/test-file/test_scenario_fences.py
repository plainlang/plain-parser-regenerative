"""Conformance tests of the functionality scenario-fences."""

CONFORMANCE = "conformance tests"
ACCEPTANCE = "acceptance tests"


def test_fence_part_of_text(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It prints:\n"
        "\n"
        "```\n"
        "# not-a-heading\n"
        "***not a section***\n"
        "> not a comment\n"
        "```\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [
            {
                "id": "runs",
                "text": "It prints:\n\n```\n# not-a-heading\n***not a section***\n> not a comment\n```",
            }
        ],
    )
    scenario.check_findings(result, [])


def test_unclosed_fence(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It prints:\n"
        "```\n"
        "# not-a-heading\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding(
                "scenario-code-block-not-closed", {"scenario_id": "runs"}, section=CONFORMANCE, scenario_id="runs"
            )
        ],
    )


def test_heading_lines(scenario):
    result = scenario.read_text_of(
        "---\n"
        "module: main\n"
        "func_id: entry-point\n"
        "---\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "# Runs\n"
        "It runs.\n"
        "\n"
        "# walks\n"
        "It walks.\n"
        "\n"
        "# empty\n"
        "\n"
        "***acceptance tests***\n"
        "\n"
        "# walks\n"
        "It walks again.\n"
        "\n"
        "# open\n"
        "It prints:\n"
        "```\n"
        "# not-a-heading\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("invalid-scenario-id", {"raw": "Runs"}, line=8, section=CONFORMANCE),
            scenario.finding(
                "scenario-without-text", {"scenario_id": "empty"}, line=14, section=CONFORMANCE, scenario_id="empty"
            ),
            scenario.finding(
                "duplicate-scenario-id", {"scenario_id": "walks"}, line=18, section=ACCEPTANCE, scenario_id="walks"
            ),
            scenario.finding(
                "scenario-code-block-not-closed", {"scenario_id": "open"}, line=21, section=ACCEPTANCE, scenario_id="open"
            ),
        ],
    )
