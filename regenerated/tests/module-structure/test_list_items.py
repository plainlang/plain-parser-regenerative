"""Conformance tests of the functionality list-items."""

TAIL = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
ALONE = "- :Implementation: is built from this module alone.\n"


def test_items_of_one_list(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "- :Implementation: has no dependencies.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "It starts the program.\n"
        "\n"
        ":Implementation: exits when done.\n"
    )
    scenario.check_tree(
        result,
        {
            "implementation reqs": [
                {"markdown": "- :Implementation: is built from this module alone."},
                {"markdown": "- :Implementation: has no dependencies."},
            ],
            "functional specs": [
                {
                    "id": "entry-point",
                    "markdown": ":Implementation: has an entry point.\nIt starts the program.\n\n:Implementation: exits when done.",
                    "linked_resources": [],
                    "conformance_tests": [],
                    "acceptance_tests": [],
                }
            ],
        },
        exact=True,
    )
    scenario.check_findings(result, [])


def test_item_code_variables(scenario):
    names = "abcdefghijk"
    assigns = "".join('{%% assign %s = "%d" %%}' % (name, number) for number, name in enumerate(names, start=1))
    outputs = ", ".join("{{ %s | code_variable }}" % name for name in names)
    result = scenario.read_text_of(
        assigns + "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: reads " + outputs + ".\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: runs {{ a | code_variable }}.\n"
    )
    scenario.check_tree(
        result,
        {
            "implementation reqs": [
                {
                    "markdown": "- :Implementation: reads " + ", ".join("{{ %s }}" % name for name in names) + ".",
                    "code_variables": [{"name": name, "value": str(number)} for number, name in enumerate(names, start=1)],
                }
            ],
            "functional specs": [
                {
                    "id": "entry-point",
                    "markdown": ":Implementation: runs {{ a }}.",
                    "linked_resources": [],
                    "code_variables": [{"name": "a", "value": "1"}],
                    "conformance_tests": [],
                    "acceptance_tests": [],
                }
            ],
        },
        exact=True,
    )
    scenario.check_findings(result, [])


def test_html_block_in_section(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        + ALONE
        + "\n"
        "<div>\n"
        "*Notes.*\n"
        "</div>\n"
        "\n"
        "Stray <b>x</b> text.\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("block-outside-functional-specs", {"raw": "<div>\n*Notes.*\n</div>"}, section="implementation reqs"),
            scenario.finding("text-outside-functional-specs", {"raw": "Stray <b>x</b> text."}, section="implementation reqs"),
        ],
    )


def test_paragraph_before_section(scenario):
    result = scenario.read_text_of(
        '{% assign c = "x" %}\n'
        "Stray {{ c | code_variable }} text.\n"
        "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "\n" + TAIL
    )
    scenario.check_findings(result, [scenario.finding("text-outside-functional-specs", {"raw": "Stray x text."})])
    assert [f.name for f in result.findings] == ["text-outside-functional-specs"]
    assert set(result.findings[0].about) == {"file"}


def test_list_before_section(scenario):
    result = scenario.read_text_of(
        "- Stray item.\n"
        "  - Nested.\n"
        "  -\n"
        "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("list-before-first-section", {"raw": "Stray item.Nested."}),
            scenario.finding("list-item-empty-or-starts-with-comment"),
        ],
    )


def test_fence_in_section(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "```\n"
        "code\n"
        "```\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result, [scenario.finding("block-outside-functional-specs", {"raw": "code"}, section="implementation reqs")]
    )


def test_thematic_break_in_section(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "[notes]: notes.md\n"
        "\n"
        "---\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result, [scenario.finding("block-outside-functional-specs", {"raw": ""}, section="implementation reqs")]
    )


def test_underscore_marker_not_a_section(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "___implementation reqs___\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [scenario.finding("text-outside-functional-specs", {"raw": "implementation reqs"}, section="implementation reqs")],
    )


def test_unclosed_frontmatter_is_body(scenario):
    result = scenario.read_text_of(
        "---\n"
        "description: The source module.\n"
        "\n"
        "***implementation reqs***\n"
        "\n" + ALONE + "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("block-outside-functional-specs", {"raw": ""}),
            scenario.finding("text-outside-functional-specs", {"raw": "description: The source module."}),
        ],
    )


def test_each_faulty_item_reported(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- > A note.\n"
        "  - More.\n"
        "\n"
        "> -\n"
        "\n"
        "* :Implementation: keeps no state.\n"
        "*\n"
        "* :Implementation: logs nothing.\n"
        "  - > A nested note.\n"
        "\n"
        "***test reqs***\n"
        "\n"
        "- :Implementation: is tested.\n"
        "- > A test note.\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=2),
            scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=4),
            scenario.finding("list-item-empty-or-starts-with-comment", section="implementation reqs", item=5),
            scenario.finding("list-item-empty-or-starts-with-comment", section="test reqs", item=2),
        ],
    )


def test_misspelled_markers_only(scenario):
    result = scenario.read_text_of(
        "***implementation req***\n"
        "\n" + ALONE + "\n"
        "***functional spec***\n"
        "\n"
        "Stray text.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("unknown-section", {"heading": "implementation req"}),
            scenario.finding("unknown-section", {"heading": "functional spec"}),
        ],
    )


def test_misspelled_functional_specs_marker(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "***functional spec***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "# second-step\n"
        ":Implementation: does a second step.\n"
        "  - > A note.\n"
        "\n"
        "***test reqs***\n"
        "\n"
        "- :Implementation: is tested.\n"
        "\n"
        "Stray text.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("unknown-section", {"heading": "functional spec"}, section="implementation reqs"),
            scenario.finding("list-item-empty-or-starts-with-comment"),
            scenario.finding("text-outside-functional-specs", {"raw": "Stray text."}, section="test reqs"),
        ],
    )


def test_line_of_include_in_for(scenario):
    scenario.write(
        "main.plain",
        "***implementation reqs***\n"
        "\n" + ALONE + "{% for n in (1..2) %}\n"
        '{% include "note.plain" %}\n'
        "{% endfor %}\n"
        "\n" + TAIL,
    )
    scenario.write("note.plain", "\nStray text.\n")
    result = scenario.read()
    stray = scenario.finding("text-outside-functional-specs", {"raw": "Stray text."}, line=5, section="implementation reqs")
    scenario.check_findings(result, [stray, stray])


def test_line_after_comment(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + '{% assign word = "Stray output." %}\n'
        "{% comment %}\n"
        "Stray text.\n"
        "{% endcomment %}{{ word }}\n"
        "\n"
        "Stray text.\n"
        "{% capture note %}A note.\n"
        "More.{% endcapture %}\n"
        "\n"
        "Late text.\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("text-outside-functional-specs", {"raw": "Stray output."}, line=7, section="implementation reqs"),
            scenario.finding("text-outside-functional-specs", {"raw": "Stray text."}, line=9, section="implementation reqs"),
            scenario.finding("text-outside-functional-specs", {"raw": "Late text."}, line=13, section="implementation reqs"),
        ],
    )


def test_line_inside_raw(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n" + ALONE + "\n"
        "{% raw %}\n"
        "Stray {{ text }}.\n"
        "{% endraw %}\n"
        "\n" + TAIL
    )
    scenario.check_findings(
        result,
        [scenario.finding("text-outside-functional-specs", {"raw": "Stray {{ text }}."}, line=6, section="implementation reqs")],
    )
