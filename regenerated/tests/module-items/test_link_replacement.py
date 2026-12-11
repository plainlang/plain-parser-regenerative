"""Conformance tests of the functionality link-replacement."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_links_replaced_at_their_place(scenario):
    result = scenario.read_text_of(
        '{% assign t = "the table" %}\n'
        + HEAD
        + "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: reads `[the data](data.json)`, draws ![the data](data.json), and reads "
        "[the data](data.json) and [{{ t | code_variable }}](table.json) at start.\n"
    )
    scenario.check_tree(
        result,
        [
            {
                "id": "entry-point",
                "markdown": ":Implementation: reads `[the data](data.json)`, draws ![the data](data.json), "
                "and reads `[resource]the data` and `[resource]the table` at start.",
                "linked_resources": [
                    {"text": "the data", "target": "data.json"},
                    {"text": "the table", "target": "table.json"},
                ],
                "conformance_tests": [],
                "acceptance_tests": [],
            }
        ],
        section=FS,
        exact=True,
    )
    scenario.check_findings(result, [])
