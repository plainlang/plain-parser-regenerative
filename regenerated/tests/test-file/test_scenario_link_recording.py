"""Conformance tests of the functionality scenario-link-recording."""


def test_link_recorded_and_replaced(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + '{% assign t = "the table" %}\n'
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        'It reads [the notes](notes.md), [the plan](plan.md "Plan") and [{{ t | code_variable }}](table.json).\n'
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [
            {
                "id": "runs",
                "text": "It reads `[resource]the notes`, `[resource]the plan` and `[resource]the table`.",
                "linked_resources": [
                    {"text": "the notes", "target": "notes.md"},
                    {"text": "the plan", "target": "plan.md"},
                    {"text": "the table", "target": "table.json"},
                ],
            }
        ],
        exact=True,
    )
    scenario.check_findings(result, [])


def test_fenced_link_not_recorded(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It prints:\n"
        "\n"
        "```\n"
        "See [missing](missing.md).\n"
        "```\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [{"id": "runs", "text": "It prints:\n\n```\nSee [missing](missing.md).\n```", "linked_resources": []}],
    )
    scenario.check_findings(result, [])


def test_comment_link_not_recorded(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n***conformance tests***\n\n# runs\nIt runs.\n> See [missing](missing.md).\n\n***acceptance tests***\n"
    )
    scenario.check_part(result, "conformance tests", [{"id": "runs", "text": "It runs.", "linked_resources": []}])
    scenario.check_findings(result, [])


def test_indented_line_is_code(scenario):
    result = scenario.read_text_of(
        scenario.FRONTMATTER
        + "\n"
        "***conformance tests***\n"
        "\n"
        "# runs\n"
        "It runs:\n"
        "\n"
        "    See [the notes](notes.md).\n"
        "\n"
        "It reads [the guide][g].\n"
        "\n"
        "[g]: guide.md\n"
        "\n"
        "***acceptance tests***\n"
    )
    scenario.check_part(
        result,
        "conformance tests",
        [{"id": "runs", "linked_resources": [{"text": "the guide", "target": "guide.md"}]}],
    )
    scenario.check_findings(result, [])


def test_whole_result_shape(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED)
    scenario.check_result(
        result,
        {
            "module": "main",
            "func_id": "entry-point",
            "conformance tests": [{"id": "runs", "text": "It runs.", "linked_resources": []}],
            "acceptance tests": [],
            "findings": [],
        },
        exact=True,
    )
