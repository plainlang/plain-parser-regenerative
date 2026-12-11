"""Conformance tests of the functionality link-text."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_not_plain_texts(scenario):
    result = scenario.read_text_of(
        '{% assign b = "a`b" %}{% assign e = "" %}\n'
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- See [](empty.md), [a <b>c</b>](html.md) and [design\n"
        "  notes](lines.md).\n"
        "- See [note`s](tick.md).\n"
        "- See [note\\`s](escaped.md), [**notes**][s] and [`notes`](code.md).\n"
        "- See [](https://example.com/notes.md).\n"
        "- See [{{ b | code_variable }}](tick-value.md) and [{{ e | code_variable }}](empty-value.md).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "[s]: strong.md\n"
    )
    not_plain = "link-text-empty-or-not-plain"
    scenario.check_findings(
        result,
        [
            scenario.finding(not_plain, {"target": "empty.md"}, section=IMPL, item=2),
            scenario.finding(not_plain, {"target": "lines.md"}, section=IMPL, item=2),
            scenario.finding(not_plain, {"target": "tick.md"}, section=IMPL, item=3),
            scenario.finding(not_plain, {"target": "escaped.md"}, section=IMPL, item=4),
            scenario.finding(not_plain, {"target": "strong.md"}, section=IMPL, item=4),
            scenario.finding(not_plain, {"target": "code.md"}, section=IMPL, item=4),
            scenario.finding(not_plain, {"target": "https://example.com/notes.md"}, section=IMPL, item=5),
            scenario.finding("link-not-relative", {"text": "", "target": "https://example.com/notes.md"}, section=IMPL, item=5),
            scenario.finding(not_plain, {"target": "tick-value.md"}, section=IMPL, item=6),
            scenario.finding(not_plain, {"target": "empty-value.md"}, section=IMPL, item=6),
        ],
    )
