"""Conformance tests of the functionality section-tree."""


def test_implementation_reqs_marker_alone(scenario):
    result = scenario.read_text_of("***implementation reqs***\n")
    scenario.check_tree(result, {"implementation reqs": []}, exact=True)
    scenario.check_findings(result, [])


def test_structure_fault_leaves_no_tree(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- > A note.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=2)],
    )
    scenario.check_tree(result, None)
