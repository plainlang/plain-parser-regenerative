"""Conformance tests of the functionality linked-resources."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_links_recorded(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: follows [the guide](guide.md), all of [the guide](guide.md).\n"
        "- :Implementation: is built from this module alone.\n"
        "  - It reads [the notes](docs/notes.md).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: reads *[deep](deep.md)* and [shallow](notes.plain.md).\n"
    )
    scenario.check_tree(
        result,
        {
            IMPL: [
                {
                    "markdown": "- :Implementation: follows `[resource]the guide`, all of `[resource]the guide`.",
                    "linked_resources": [
                        {"text": "the guide", "target": "guide.md"},
                        {"text": "the guide", "target": "guide.md"},
                    ],
                },
                {
                    "markdown": "- :Implementation: is built from this module alone.\n  - It reads `[resource]the notes`.",
                    "linked_resources": [{"text": "the notes", "target": "docs/notes.md"}],
                },
            ],
            FS: [
                {
                    "id": "entry-point",
                    "markdown": ":Implementation: reads *`[resource]deep`* and `[resource]shallow`.",
                    "linked_resources": [
                        {"text": "deep", "target": "deep.md"},
                        {"text": "shallow", "target": "notes.plain.md"},
                    ],
                    "conformance_tests": [],
                    "acceptance_tests": [],
                }
            ],
        },
        exact=True,
    )
    scenario.check_findings(result, [])


def test_images_autolinks_and_code_spans_not_links(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: draws ![a diagram](diagram.png), reads <https://example.com/notes.md> and names `[notes](notes.md)`.\n"
        "  > See [notes](notes.md).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_tree(
        result,
        [
            {
                "markdown": "- :Implementation: draws ![a diagram](diagram.png), reads <https://example.com/notes.md> "
                "and names `[notes](notes.md)`."
            }
        ],
        section=IMPL,
        exact=True,
    )
    scenario.check_findings(result, [])
