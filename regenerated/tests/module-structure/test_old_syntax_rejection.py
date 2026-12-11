"""Conformance tests of the functionality old-syntax-rejection."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "# entry-point\n:Implementation: has an entry point.\n"
FS = "functional specs"


def test_paragraph_before_first_heading(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n:Implementation: has an entry point.\n\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [scenario.finding("content-before-first-functionality", {"raw": ":Implementation: has an entry point."}, section=FS)],
    )


def test_list_before_first_heading(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n- :Implementation: has an entry point.\n-\n\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("content-before-first-functionality", {"raw": ":Implementation: has an entry point."}, section=FS),
            scenario.finding("list-item-empty-or-starts-with-comment", section=FS),
        ],
    )


def test_fence_before_first_heading(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n\n```\ncode\n```\n\n" + ENTRY)
    scenario.check_findings(
        result, [scenario.finding("content-before-first-functionality", {"raw": "code"}, section=FS)]
    )


def test_empty_functional_specs(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n")
    scenario.check_findings(result, [scenario.finding("functional-specs-without-functionality", section=FS)])


def test_setext_heading_before_first_functionality(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n\nentry-point\n===========\n\n" + ENTRY)
    scenario.check_findings(
        result, [scenario.finding("content-before-first-functionality", {"raw": "entry-point"}, section=FS)]
    )


def test_line_after_whitespace_control(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "{% if true -%}\n"
        "\n"
        "\n"
        "Stray text.\n"
        "{% endif %}\n"
        "\n"
        "***functional specs***\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("text-outside-functional-specs", {"raw": "Stray text."}, line=8, section="implementation reqs"),
            scenario.finding("functional-specs-without-functionality", line=None, section=FS),
        ],
    )
