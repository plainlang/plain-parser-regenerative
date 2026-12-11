"""Conformance tests of the functionality section-markers."""


def test_escaped_asterisk_is_text(scenario):
    result = scenario.read_text_of(
        '{% assign s = "implementation reqs" %}\n'
        "***implementation\\*reqs <b>(old)</b>***\n"
        "\n"
        "***{{ s | code_variable }}***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result, [scenario.finding("unknown-section", {"heading": "implementation*reqs <b>(old)</b>"})]
    )


def test_inline_construct_marker_is_text(scenario):
    result = scenario.read_text_of(
        "***a *b* c***\n"
        "\n"
        "***implementation reqs***  \n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***`implementation reqs`***\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("text-outside-functional-specs", {"raw": "implementation reqs"}, section="implementation reqs"),
            scenario.finding("text-outside-functional-specs", {"raw": "a b c"}),
        ],
    )
