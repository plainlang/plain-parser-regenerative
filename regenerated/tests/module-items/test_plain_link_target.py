"""Conformance tests of the functionality plain-link-target."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_plain_targets(scenario):
    scenario.write("spec.plain", scenario.WELL_FORMED)
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- See [spec](spec.plain) and [old](old.plain).\n"
        "- See [](new.plain).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("link-to-plain-file", {"target": "spec.plain"}, section=IMPL, item=2),
            scenario.finding("link-to-plain-file", {"target": "old.plain"}, section=IMPL, item=2),
            scenario.finding("link-to-plain-file", {"target": "new.plain"}, section=IMPL, item=3),
            scenario.finding("link-text-empty-or-not-plain", {"target": "new.plain"}, section=IMPL, item=3),
        ],
    )
