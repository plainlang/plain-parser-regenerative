"""Conformance tests of the functionality scenario-comment-rule."""

CONFORMANCE = "conformance tests"


def test_comment_above_heading(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n> A note.\n# runs\nIt runs.\n\n***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs"}])
    scenario.check_findings(result, [])


def test_comment_above_section_line(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "> Smoke tests.\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "> A note.\n"
        "## Sub\n"
        "\n"
        "> Last note.\n"
        "***\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-file-line-joined-to-comment"),
            scenario.finding("test-file-line-joined-to-comment", section=CONFORMANCE, scenario_id="runs"),
            scenario.finding("unknown-test-file-section", {"raw": "***"}, section=CONFORMANCE),
        ],
    )


def test_bullet_and_break_under_comments(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "> A note.\n"
        "- It prints a line.\n"
        "\n"
        "> Another note.\n"
        "---\n"
        "\n"
        "> A third note.\n"
        "<div>x</div>\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [{"id": "runs", "text": "It runs.\n\n- It prints a line.\n\n---\n\n<div>x</div>"}],
    )
    scenario.check_findings(result, [])


def test_joined_lines(scenario):
    scenario.write("steps.txt", "> A note.\nIt continues the note.\n")
    result = scenario.read_text_of(
        "---\n"
        "module: main\n"
        "func_id: entry-point\n"
        "---\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        '{% include "steps.txt" %}\n'
        "> Another note.\n"
        "It goes on.\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-file-line-joined-to-comment", line=9, section=CONFORMANCE, scenario_id="runs"),
            scenario.finding("test-file-line-joined-to-comment", line=11, section=CONFORMANCE, scenario_id="runs"),
        ],
    )


def test_joined_lines_hide_own_fault(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "> Smoke tests.\n"
        "These are smoke tests.\n"
        "\n"
        "> Another note.\n"
        "***conformance test***\n"
        "\n"
        "***conformance tests***\n"
        "\n"
        "> A note.\n"
        "Smoke tests.\n"
        "# runs\n"
        "It runs.\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-file-line-joined-to-comment"),
            scenario.finding("test-file-line-joined-to-comment"),
            scenario.finding("test-file-line-joined-to-comment", section=CONFORMANCE),
        ],
    )
