"""Conformance tests of the functionality frontmatter."""

BODY = (
    "***implementation reqs***\n"
    "\n"
    "- :Implementation: is built from this module alone.\n"
    "\n"
    "***functional specs***\n"
    "\n"
    "# entry-point\n"
    ":Implementation: has an entry point.\n"
)


def test_empty_frontmatter(scenario):
    result = scenario.read_text_of("---\n---\n" + BODY)
    scenario.check_text(result, "\n\n" + BODY)
    scenario.check_findings(result, [])


def test_blank_lines_before_frontmatter(scenario):
    result = scenario.read_text_of("\n\n---\ndescription: The source module.\n---\n" + BODY)
    scenario.check_text(result, "\n" * 5 + BODY)
    scenario.check_findings(result, [])


def test_scalars_are_text(scenario):
    result = scenario.read_text_of("---\nplain: 0.4\ndescription: yes\ncount: !!int 3\n---\n" + BODY)
    scenario.check_frontmatter(result, {"plain": "0.4", "description": "yes", "count": "3"})
    scenario.check_findings(result, [])


def test_frontmatter_not_liquid(scenario):
    result = scenario.read_text_of("---\ndescription: Uses {{ name }} in text.\n---\n" + BODY)
    scenario.check_frontmatter(result, {"description": "Uses {{ name }} in text."})
    scenario.check_findings(result, [])


def test_dashes_in_body_are_not_frontmatter(scenario):
    text = BODY + "\n---\n\nNotes.\n\n---\n\nMore.\n"
    result = scenario.read_text_of(text)
    scenario.check_text(result, text)
    scenario.check_findings(result, [])


def test_invalid_yaml(scenario):
    result = scenario.read_text_of("---\ndescription: [unclosed\n---\n" + BODY)
    scenario.check_findings(
        result, [{"name": "frontmatter-not-yaml", "fields": {}, "about": {"file": "main.plain"}}]
    )


def test_duplicate_key(scenario):
    result = scenario.read_text_of("---\ndescription: The source module.\ndescription: Again.\n---\n" + BODY)
    scenario.check_findings(
        result, [{"name": "frontmatter-not-yaml", "fields": {}, "about": {"file": "main.plain"}}]
    )


def test_frontmatter_not_mapping(scenario):
    result = scenario.read_text_of("---\n- requires\n- base\n---\n" + BODY)
    scenario.check_findings(
        result, [{"name": "frontmatter-not-mapping", "fields": {}, "about": {"file": "main.plain"}}]
    )


def test_base64_and_invalid_yaml(scenario):
    text = "---\ndescription: [unclosed\n---\n" + BODY[:-1] + " " + "A" * 8192 + "\n"
    result = scenario.read_text_of(text)
    scenario.check_findings(
        result,
        [
            {"name": "base64-data-in-plain-file", "fields": {"length": 8192}, "about": {"file": "main.plain"}},
            {"name": "frontmatter-not-yaml", "fields": {}, "about": {"file": "main.plain"}},
        ],
    )
