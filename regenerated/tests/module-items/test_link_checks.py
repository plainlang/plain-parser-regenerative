"""Conformance tests of the functionality link-checks."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_not_relative_targets(scenario):
    result = scenario.read_text_of(
        '{% assign d = "/srv" %}\n'
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        '- See [notes](<https://example.com/notes.plain> "Notes"), [mail](mailto:a@b.c) and [docs](docs/notes.md).\n'
        "- It reads [n]({{ d | code_variable }}/n.md).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: reads [spec](/srv/spec.md).\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("link-not-relative", {"text": "notes", "target": "https://example.com/notes.plain"}, section=IMPL, item=2),
            scenario.finding("link-not-relative", {"text": "mail", "target": "mailto:a@b.c"}, section=IMPL, item=2),
            scenario.finding("link-not-relative", {"text": "n", "target": "/srv/n.md"}, section=IMPL, item=3),
            scenario.finding("link-not-relative", {"text": "spec", "target": "/srv/spec.md"}, section=FS, func_id="entry-point"),
        ],
    )
