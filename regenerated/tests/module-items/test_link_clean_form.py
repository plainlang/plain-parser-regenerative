"""Conformance tests of the functionality link-clean-form."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
IMPL = "implementation reqs"
FS = "functional specs"


def test_unclean_targets(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- See [notes](docs/..) and [notes](./notes.md).\n"
        "- See [notes](docs//notes.md) and [notes](docs/../notes.md).\n"
        "- See [shared](../shared/notes.md) and [here](.).\n"
        "- See [spec](./spec.plain).\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    unclean = "link-target-path-not-simplified"
    scenario.check_findings(
        result,
        [
            scenario.finding(unclean, {"target": "docs/..", "clean": "."}, section=IMPL, item=2),
            scenario.finding(unclean, {"target": "./notes.md", "clean": "notes.md"}, section=IMPL, item=2),
            scenario.finding(unclean, {"target": "docs//notes.md", "clean": "docs/notes.md"}, section=IMPL, item=3),
            scenario.finding(unclean, {"target": "docs/../notes.md", "clean": "notes.md"}, section=IMPL, item=3),
            scenario.finding(unclean, {"target": "./spec.plain", "clean": "spec.plain"}, section=IMPL, item=5),
            scenario.finding("link-to-plain-file", {"target": "./spec.plain"}, section=IMPL, item=5),
        ],
    )
