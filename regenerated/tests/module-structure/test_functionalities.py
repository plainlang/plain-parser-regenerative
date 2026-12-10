"""Conformance tests of the functionality functionalities."""

HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "# entry-point\n:Implementation: has an entry point.\n"
FS = "functional specs"


def functionality(func_id, markdown):
    return {
        "id": func_id,
        "markdown": markdown,
        "linked_resources": [],
        "conformance_tests": [],
        "acceptance_tests": [],
    }


def test_liquid_writes_functionality(scenario):
    result = scenario.read_text_of(
        '{% assign second = "step-2" %}{% assign third = "step-3" %}\n'
        + HEAD
        + "***functional specs***\n"
        "\n"
        + ENTRY
        + "\n"
        "# {{ second }}\n"
        ":Implementation: does the second step.\n"
        "\n"
        "# {{ third | code_variable }}\n"
        ":Implementation: does the third step.\n"
    )
    scenario.check_tree(
        result,
        [
            functionality("entry-point", ":Implementation: has an entry point."),
            functionality("step-2", ":Implementation: does the second step."),
            functionality("step-3", ":Implementation: does the third step."),
        ],
        section=FS,
    )
    scenario.check_findings(result, [])


def test_heading_outside_functional_specs(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "# entry-point\n\n"
        "***functional specs***\n\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [scenario.finding("heading-outside-functional-specs", {"raw": "entry-point"}, section="implementation reqs")],
    )


def test_heading_level_two(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n\n## entry-point\n:Implementation: has an entry point.\n")
    scenario.check_findings(
        result, [scenario.finding("heading-not-level-one", {"level": 2, "raw": "entry-point"}, section=FS)]
    )


def test_invalid_func_id(scenario):
    result = scenario.read_text_of(HEAD + "***functional specs***\n\n# Entry_Point\n:Implementation: has an entry point.\n")
    scenario.check_findings(result, [scenario.finding("invalid-func-id", {"raw": "Entry_Point"}, section=FS)])


def test_functionality_without_body(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n# entry-point\n\n# second-step\n:Implementation: has a second step.\n"
    )
    scenario.check_findings(
        result,
        [scenario.finding("functionality-without-body", {"func_id": "entry-point"}, section=FS, func_id="entry-point")],
    )


SETEXT_BODY = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.

entry-point
===========

<details>
# second-step
:Implementation: does a second step.
# third-step

<!--
***test reqs***
-->

<details>
<summary>Example</summary>
```plain
# fourth-step
```
</details>

```
# not-a-step
```
"""


def test_setext_heading_in_body(scenario):
    result = scenario.read_text_of(SETEXT_BODY)
    scenario.check_findings(
        result,
        [
            scenario.finding("underlined-heading", {"raw": "entry-point"}, section=FS, func_id="entry-point"),
            scenario.finding("line-inside-html-block", section=FS, func_id="entry-point"),
            scenario.finding("line-inside-html-block", section=FS, func_id="entry-point"),
            scenario.finding("line-inside-html-block", section=FS, func_id="entry-point"),
        ],
    )


def test_setext_heading_in_list_item(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "  Title\n"
        "  -----\n"
        "\n"
        "***functional specs***\n"
        "\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [scenario.finding("underlined-heading", {"raw": "Title"}, section="implementation reqs", item=1)],
    )


def test_setext_heading_outside_functional_specs(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "entry-point\n"
        "===========\n"
        "\n"
        "***functional specs***\n"
        "\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [scenario.finding("block-outside-functional-specs", {"raw": "entry-point"}, section="implementation reqs")],
    )


def test_duplicate_and_empty_body(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n# entry-point\n\n# entry-point\n:Implementation: has an entry point.\n\n- > A note.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("duplicate-func-id", {"func_id": "entry-point"}, section=FS, func_id="entry-point"),
            scenario.finding("functionality-without-body", {"func_id": "entry-point"}, section=FS, func_id="entry-point"),
            scenario.finding("list-item-empty-or-starts-with-comment", section=FS, func_id="entry-point"),
        ],
    )


def test_fault_under_first_functionality(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n"
        "# first-step\n"
        ":Implementation: does a first step.\n"
        "\n"
        "Notes\n"
        "-----\n"
        "\n"
        "- > A note.\n"
        "\n"
        "## Details\n"
        "\n"
        "- > Another note.\n"
        "\n"
        "# second-step\n"
        ":Implementation: does a second step.\n"
    )
    scenario.check_findings(
        result,
        [
            scenario.finding("underlined-heading", {"raw": "Notes"}, section=FS, func_id="first-step"),
            scenario.finding("list-item-empty-or-starts-with-comment", section=FS, func_id="first-step"),
            scenario.finding("heading-not-level-one", {"level": 2, "raw": "Details"}, section=FS),
            scenario.finding("list-item-empty-or-starts-with-comment", section=FS),
        ],
    )


def test_heading_with_several_faults(scenario):
    result = scenario.read_text_of(
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "## Bad_Id\n\n"
        "***functional specs***\n\n" + ENTRY
    )
    scenario.check_findings(
        result,
        [scenario.finding("heading-outside-functional-specs", {"raw": "Bad_Id"}, section="implementation reqs")],
    )


def test_level_two_heading_hides_empty_body(scenario):
    result = scenario.read_text_of(
        HEAD + "***functional specs***\n\n# entry-point\n## details\n:Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result, [scenario.finding("heading-not-level-one", {"level": 2, "raw": "details"}, section=FS)]
    )
