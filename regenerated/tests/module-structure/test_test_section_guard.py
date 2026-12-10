"""Conformance tests of the functionality test-section-guard."""


def test_marker_named_in_body(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED[:-2] + ", and `***acceptance tests***` is not a section here.\n"
    )
    scenario.check_findings(result, [])


def test_acceptance_tests_line(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***acceptance tests***  \n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(result, [scenario.finding("test-section-in-module", {"heading": "acceptance tests"})])


def test_both_test_section_lines(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + "\n"
        "> A note.\n"
        "***conformance tests***\n"
        "\n"
        '{% assign t = "***acceptance tests***" %}{{ t }}\n'
        "\n"
        "{{ t | code_variable }}\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("test-section-in-module", {"heading": "conformance tests"}),
            scenario.finding("test-section-in-module", {"heading": "acceptance tests"}),
            scenario.finding("test-section-in-module", {"heading": "acceptance tests"}),
        ],
    )


def test_tab_indented_line(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\t***acceptance tests***\n")
    scenario.check_findings(result, [scenario.finding("test-section-in-module", {"heading": "acceptance tests"})])


def test_inside_fence(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\n```\n***acceptance tests***\n```\n")
    scenario.check_findings(result, [scenario.finding("test-section-in-module", {"heading": "acceptance tests"})])


def test_liquid_before_test_section_guard(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***acceptance tests***\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "{{ missing }}\n"
    )
    scenario.check_findings(result, [scenario.finding("undefined-liquid-variable", {"template": "main"})])


def test_test_section_guard_before_blocks(scenario):
    result = scenario.read_text_of(
        "Stray text.\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***acceptance tests***\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(result, [scenario.finding("test-section-in-module", {"heading": "acceptance tests"})])
