"""Conformance tests of the functionality comments."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "# entry-point\n:Implementation: has an entry point.\n"
FS = "functional specs"


def entry(markdown):
    return {
        "id": "entry-point",
        "markdown": markdown,
        "linked_resources": [],
        "conformance_tests": [],
        "acceptance_tests": [],
    }


def test_comments_outside_functionalities(scenario):
    result = scenario.read_text_of(
        "> First comment.\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "> Second comment.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "> Third comment.\n"
        "\n" + ENTRY
    )
    scenario.check_tree(
        result,
        {
            "implementation reqs": [{"markdown": "- :Implementation: is built from this module alone."}],
            "functional specs": [entry(":Implementation: has an entry point.")],
        },
    )
    scenario.check_findings(result, [])


def test_comment_in_item(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "  > A comment.\n"
        "\n"
        "\n"
        "***functional specs***\n"
        "\n" + ENTRY
    )
    scenario.check_tree(
        result, [{"markdown": "- :Implementation: is built from this module alone."}], section="implementation reqs"
    )
    scenario.check_findings(result, [])


def test_comment_above_heading(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n> Why it exists.\n" + ENTRY + "\n> A note.\n<div>Kept.</div>\n"
    )
    scenario.check_tree(
        result, [entry(":Implementation: has an entry point.\n\n<div>Kept.</div>")], section=FS
    )
    scenario.check_findings(result, [])


def test_gt_in_code_block_is_code(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\n```\n> not a comment\n```\n")
    scenario.check_tree(
        result, [entry(":Implementation: has an entry point.\n\n```\n> not a comment\n```")], section=FS
    )
    scenario.check_findings(result, [])


def test_comment_lazy_line_in_body(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- > A note.\n"
        "It goes on.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "> > A comment.\n"
        "It continues the comment.\n"
        "And again.\n"
        "\n"
        ":Implementation: has a second paragraph.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("line-joined-to-comment", section=FS, func_id="entry-point"),
            scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=2),
            scenario.finding("line-joined-to-comment", section="implementation reqs", item=2),
        ],
    )


def test_marker_after_comment_line(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "> A comment.\n"
        "***test reqs***\n"
        "\n"
        "***functional specs***\n"
        "\n" + ENTRY
    )
    scenario.check_findings(result, [scenario.finding("line-joined-to-comment", section="implementation reqs")])


def test_comment_only_body(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n\n# entry-point\n> A comment.\n")
    scenario.check_findings(
        result,
        [scenario.finding("functionality-without-body", {"func_id": "entry-point"}, section=FS, func_id="entry-point")],
    )


def test_line_below_include(scenario):
    scenario.write(
        "main.plain",
        "---\n"
        "description: Reqs.\n"
        'plain: "0.4"\n'
        "---\n"
        "***implementation reqs***\n"
        "\n"
        '{% include "reqs.plain" %}\n'
        "\n"
        "Stray text.\n"
        "\n"
        "-\n"
        "- > A note.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "> > A comment.\n"
        "It continues the comment.\n"
        "\n"
        "<details>\n"
        "# second-step\n",
    )
    scenario.write(
        "reqs.plain",
        "- :Implementation: is built from this module alone.\n"
        "- :Implementation: is tested.\n"
        "- :Implementation: is fast.\n",
    )
    result = scenario.read()
    scenario.check_findings(
        result,
        [
            scenario.finding("text-outside-functional-specs", {"raw": "Stray text."}, line=9, section="implementation reqs"),
            scenario.finding("list-item-empty-or-starts-with-comment", line=11, section="implementation reqs", item=4),
            scenario.finding("list-item-empty-or-starts-with-comment", line=12, section="implementation reqs", item=5),
            scenario.finding("line-joined-to-comment", line=20, section=FS, func_id="entry-point"),
            scenario.finding("line-inside-html-block", line=23, section=FS, func_id="entry-point"),
        ],
    )


def test_misspelled_marker_after_comment_line(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "> A comment.\n"
        "***test req***\n"
        "\n"
        "***functional specs***\n"
        "\n" + ENTRY
    )
    scenario.check_findings(result, [scenario.finding("line-joined-to-comment", section="implementation reqs")])
