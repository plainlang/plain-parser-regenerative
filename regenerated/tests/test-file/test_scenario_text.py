"""Conformance tests of the functionality scenario-text."""

CONFORMANCE = "conformance tests"


def test_scenario_text_read(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "> A note.\n"
        "\n"
        "It runs.\n"
        "\n"
        "It exits.\n"
        "\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result, "conformance tests", [{"id": "runs", "text": "It runs.\n\nIt exits.", "linked_resources": []}]
    )
    scenario.check_findings(result, [])


def test_comment_between_paragraphs(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n# runs\nIt runs.\n> A note.\n\nIt exits.\n\n***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs", "text": "It runs.\n\nIt exits."}])
    scenario.check_findings(result, [])


def test_code_variable_in_scenario(scenario):
    scenario.write("entry.liquid", "{{ main_file | code_variable }}\n")
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n# runs\n"
        'Run {% include "entry.liquid", main_file: "app.py" %} and see hello.\n'
        "\n***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [
            {
                "id": "runs",
                "text": "Run {{ main_file }} and see hello.",
                "code_variables": [{"name": "main_file", "value": "app.py"}],
            }
        ],
    )
    scenario.check_findings(result, [])


def test_comment_only_scenario(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER + "\n***conformance tests***\n\n# runs\n> A note.\n\n***acceptance tests***\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("scenario-without-text", {"scenario_id": "runs"}, section=CONFORMANCE, scenario_id="runs")],
    )


def test_bad_id_and_empty_text(scenario):
    result = scenario.read_text_of(scenario.FRONTMATTER + "\n***conformance tests***\n\n# Runs\n\n***acceptance tests***\n")
    scenario.check_findings(
        result,
        [
            scenario.finding("invalid-scenario-id", {"raw": "Runs"}, section=CONFORMANCE),
            scenario.finding("scenario-without-text", {"scenario_id": "Runs"}, section=CONFORMANCE),
        ],
    )
