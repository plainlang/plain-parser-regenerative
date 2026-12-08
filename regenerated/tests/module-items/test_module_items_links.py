# conformance tests of module-items:link-replacement
# conformance tests of module-items:linked-resources
from plain_parser import read_module

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"


def _run(tmp_path, main):
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


# conformance scenario links-replaced-at-their-place of module-items:link-replacement
def test_links_replaced_at_their_place(tmp_path):
    main = (
        '{% assign t = "the table" %}\n' + HEAD + "***functional specs***\n\n# entry-point\n"
        ":Implementation: reads `[the data](data.json)`, draws ![the data](data.json), "
        "and reads [the data](data.json) and [{{ t | code_variable }}](table.json) at start.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    exp = [
        {
            "id": "entry-point",
            "markdown": ":Implementation: reads `[the data](data.json)`, draws ![the data](data.json), and reads `[resource]the data` and `[resource]the table` at start.",
            "linked_resources": [
                {"text": "the data", "target": "data.json"},
                {"text": "the table", "target": "table.json"},
            ],
            "conformance_tests": [],
            "acceptance_tests": [],
        }
    ]
    assert res.tree["functional specs"] == exp, res.tree["functional specs"]


# conformance scenario links-recorded of module-items:linked-resources
def test_links_recorded(tmp_path):
    main = (
        "***implementation reqs***\n\n"
        "- :Implementation: follows [the guide](guide.md), all of [the guide](guide.md).\n"
        "- :Implementation: is built from this module alone.\n"
        "  - It reads [the notes](docs/notes.md).\n\n"
        "***functional specs***\n\n# entry-point\n"
        ":Implementation: reads *[deep](deep.md)* and [shallow](notes.plain.md).\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    exp = {
        "implementation reqs": [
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
        "functional specs": [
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
    }
    assert res.tree == exp, res.tree


# conformance scenario images-autolinks-and-code-spans-not-links of module-items:linked-resources
def test_images_autolinks_and_code_spans_not_links(tmp_path):
    main = (
        "***implementation reqs***\n\n"
        "- :Implementation: draws ![a diagram](diagram.png), reads <https://example.com/notes.md> and names `[notes](notes.md)`.\n"
        "  > See [notes](notes.md).\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    exp = [
        {
            "markdown": "- :Implementation: draws ![a diagram](diagram.png), reads <https://example.com/notes.md> and names `[notes](notes.md)`."
        }
    ]
    assert res.tree["implementation reqs"] == exp, res.tree["implementation reqs"]
