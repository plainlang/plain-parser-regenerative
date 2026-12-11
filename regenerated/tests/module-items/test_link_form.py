"""Conformance tests of the functionality link-form."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_reference_style_only_fails(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        '- See [notes](notes.md "Notes") and [plans](<plans.md>).\n'
        "- See [notes\\_v2](notes-v2.md), [old\\]v2](old.md), [mine](my\\_notes.md), [a &amp; b](a.md) and [n]( n.md ).\n"
        "- See [guide](<./guide.md>).\n"
        "- See [draft][d\\]].\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point, see [ref][r].\n"
        "\n"
        "[r]: ref.md\n"
        "[d\\]]: draft.md\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("link-target-path-not-simplified", {"target": "./guide.md", "clean": "guide.md"}, section=IMPL, item=4),
            scenario.finding("link-in-unsupported-form", {"text": "draft", "target": "draft.md"}, section=IMPL, item=5),
            scenario.finding("link-in-unsupported-form", {"text": "ref", "target": "ref.md"}, section=FS, func_id="entry-point"),
        ],
    )
    scenario.check_tree(
        result,
        {
            IMPL: [
                {"markdown": "- :Implementation: is built from this module alone."},
                {
                    "markdown": "- See `[resource]notes` and `[resource]plans`.",
                    "linked_resources": [
                        {"text": "notes", "target": "notes.md"},
                        {"text": "plans", "target": "plans.md"},
                    ],
                },
                {
                    "markdown": "- See `[resource]notes_v2`, `[resource]old]v2`, `[resource]mine`, `[resource]a & b` and `[resource]n`.",
                    "linked_resources": [
                        {"text": "notes_v2", "target": "notes-v2.md"},
                        {"text": "old]v2", "target": "old.md"},
                        {"text": "mine", "target": "my_notes.md"},
                        {"text": "a & b", "target": "a.md"},
                        {"text": "n", "target": "n.md"},
                    ],
                },
                {"markdown": "- See `[resource]guide`."},
                {
                    "markdown": "- See `[resource]draft`.",
                    "linked_resources": [{"text": "draft", "target": "draft.md"}],
                },
            ],
            FS: [{"id": "entry-point", "linked_resources": [{"text": "ref", "target": "ref.md"}]}],
        },
    )
