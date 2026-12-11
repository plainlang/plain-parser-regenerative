"""Conformance tests of the functionality item-text."""


def test_nested_item_text(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "  - It has one file.\n"
        "    - The file is small.\n"
        "- :Implementation: reads one module.\n"
        "\n"
        "  It reads it once.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_tree(
        result,
        [
            {"markdown": "- :Implementation: is built from this module alone.\n  - It has one file.\n    - The file is small."},
            {"markdown": "- :Implementation: reads one module.\n\n  It reads it once."},
        ],
        section="implementation reqs",
    )
    scenario.check_findings(result, [])


def test_body_text(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point\n"
        "that spans two lines.\n"
        "- It prints `hello`.\n"
        "  - It prints nothing else.\n"
        "\n"
        ":Implementation: has a second paragraph.\n"
    )
    scenario.check_tree(
        result,
        [
            {
                "id": "entry-point",
                "markdown": ":Implementation: has an entry point\nthat spans two lines.\n- It prints `hello`.\n  - It prints nothing else.\n\n:Implementation: has a second paragraph.",
                "linked_resources": [],
                "conformance_tests": [],
                "acceptance_tests": [],
            }
        ],
        section="functional specs",
    )
    scenario.check_findings(result, [])


def test_comment_in_body(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\n> A comment.\n")
    scenario.check_tree(
        result,
        [
            {
                "id": "entry-point",
                "markdown": ":Implementation: has an entry point.",
                "linked_resources": [],
                "conformance_tests": [],
                "acceptance_tests": [],
            }
        ],
        section="functional specs",
    )
    scenario.check_findings(result, [])


def test_base64_finding_keeps_tree(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED[:-1] + " " + "A" * 8192 + "\n")
    scenario.check_findings(
        result, [scenario.finding("base64-data-in-plain-file", {"length": 8192})]
    )
    scenario.check_tree(
        result,
        [{"markdown": "- :Implementation: is built from this module alone."}],
        section="implementation reqs",
    )
