"""Conformance tests of the functionality include-tag."""

MAIN = {"file": "main.plain"}


def test_include_renders_template(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '{% include "reqs.plain" %}\n')
    scenario.write("reqs.plain", "- :Implementation: is tested.\n- :Implementation: is fast.\n")
    result = scenario.read()
    scenario.check_included_templates(
        result, {"reqs.plain": "- :Implementation: is tested.\n- :Implementation: is fast.\n"}
    )
    scenario.check_findings(result, [])


def test_include_trailing_whitespace_dropped(scenario):
    scenario.write(
        "main.plain", scenario.WELL_FORMED + 'It is built from {% include "words.plain", rest: "alone   " %}.\n'
    )
    scenario.write("words.plain", "this module {{ rest }}\n\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "It is built from this module alone   .\n")
    assert "this module alone   ." in result.text
    scenario.check_findings(result, [])


def test_include_after_list_marker(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n- It does\n  - {% include "steps.plain" %}\n')
    scenario.write("steps.plain", "first\nsecond\nthird\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n- It does\n  - first\n  second\n  third\n")
    scenario.check_findings(result, [])


def test_include_keeps_backslash_n(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n  {% include "quote.plain" %}\n')
    scenario.write("quote.plain", 'Write "a\\nb".\nDone.\n')
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + '\n  Write "a\\nb".\n  Done.\n')
    scenario.check_findings(result, [])


def test_include_value_lines_indented(scenario):
    scenario.write(
        "main.plain",
        scenario.WELL_FORMED + '\n- It prints\n  {% include "value.plain", text: "two lines\n\nof text" %}\n',
    )
    scenario.write("value.plain", "{{ text }}\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n- It prints\n  two lines\n\n  of text\n")
    scenario.check_findings(result, [])


def test_include_nested_indented(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n  {% include "outer.plain" %}\n')
    scenario.write("outer.plain", 'It lists:\n  {% include "inner.plain" %}\n')
    scenario.write("inner.plain", "one\ntwo\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n  It lists:\n    one\n    two\n")
    scenario.check_findings(result, [])


def test_include_optional_argument_left_out(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "title.plain" %}\n')
    scenario.write("title.plain", "{% if title %}Title: {{ title }}{% else %}untitled{% endif %}\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\nuntitled\n")
    scenario.check_findings(result, [])


def test_include_sees_module_variables(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% assign product = "Board" %}\n{% include "name.plain" %}\n')
    scenario.write("name.plain", "It names {{ product }}.\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n\nIt names Board.\n")
    scenario.check_findings(result, [])


def test_include_argument_hides_variable(scenario):
    scenario.write(
        "main.plain",
        scenario.WELL_FORMED
        + '\n{% assign product = "Board" %}\n{% include "name.plain", product: "Card" %}\nIt is {{ product }}.\n',
    )
    scenario.write("name.plain", "It names {{ product }}.\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n\nIt names Card.\nIt is Board.\n")
    scenario.check_findings(result, [])


def test_include_assign_stays_visible(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "set.plain" %}\nIt is {{ size }}.\n')
    scenario.write("set.plain", '{% assign size = "large" %}\n')
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "\n\nIt is large.\n")
    scenario.check_findings(result, [])


def test_include_from_template_dir(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '{% include "reqs.plain" %}\n')
    scenario.write("templates/reqs.plain", "- :Implementation: is tested.\n- :Implementation: is fast.\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "- :Implementation: is tested.\n- :Implementation: is fast.\n")
    scenario.check_findings(result, [])


def test_include_module_directory_first(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '{% include "reqs.plain" %}\n')
    scenario.write("reqs.plain", "- :Implementation: is tested.\n- :Implementation: is fast.\n")
    scenario.write("templates/reqs.plain", "- :Implementation: is read from the template directory.\n")
    result = scenario.read()
    scenario.check_text(result, scenario.WELL_FORMED + "- :Implementation: is tested.\n- :Implementation: is fast.\n")
    scenario.check_findings(result, [])


def test_include_on_comment_line(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '\n{% assign product = "Board" %}\n> It names {{ product }}. {% include "missing.plain" %}\n'
    )
    scenario.check_text(
        result, scenario.WELL_FORMED + '\n\n> It names Board. {% include "missing.plain" %}\n'
    )
    scenario.check_findings(result, [])


def test_include_on_indented_comment_line(scenario):
    scenario.write(
        "main.plain",
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        '  >{%include "missing.plain"%}\n'
        '  {% include "note.plain" %}\n'
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n",
    )
    scenario.write("note.plain", '> A note. {% include "missing.plain" %}\n')
    result = scenario.read()
    scenario.check_text(
        result,
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        '  >{%include "missing.plain"%}\n'
        '  > A note. {% include "missing.plain" %}\n'
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n",
    )
    scenario.check_findings(result, [])


def test_missing_template(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "step.plain" %}\n{% include "missing.plain" %}\n')
    scenario.write("step.plain", "It steps.\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "included-template-not-found", "fields": {"template": "missing.plain"}, "about": MAIN}],
    )


def test_include_gt_mid_line(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + 'It holds a > b {% include "missing.plain" %}\n')
    scenario.check_findings(
        result,
        [{"name": "included-template-not-found", "fields": {"template": "missing.plain"}, "about": MAIN}],
    )


def test_template_syntax_error(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "broken.plain" %}\n')
    scenario.write("broken.plain", "It is {% if %} broken.\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "invalid-liquid", "fields": {"template": scenario.path("broken.plain")}, "about": MAIN}],
    )


def test_template_unknown_filter(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "broken.plain" %}\n')
    scenario.write("broken.plain", 'It is {{ "x" | nosuch }}.\n')
    scenario.check_findings(
        scenario.read(),
        [{"name": "invalid-liquid", "fields": {"template": scenario.path("broken.plain")}, "about": MAIN}],
    )


def test_template_dir_syntax_error(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "broken.plain" %}\n')
    scenario.write("templates/broken.plain", "It is fine.\nIt is {% if %} broken.\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "invalid-liquid", "fields": {"template": scenario.path("templates/broken.plain")}, "about": MAIN}],
    )


def test_template_not_utf8(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "notes.plain" %}\n')
    scenario.write("notes.plain", b"caf\xe9\n")
    result = scenario.read()
    scenario.check_findings(
        result,
        [{"name": "template-not-utf8", "fields": {"template": scenario.path("notes.plain")}, "about": MAIN}],
    )


def test_undefined_variable_in_template(scenario):
    scenario.write("main.plain", scenario.WELL_FORMED + '\n{% include "title.liquid" %}\n')
    scenario.write("title.liquid", "{{ name }}\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "undefined-liquid-variable", "fields": {"template": scenario.path("title.liquid")}, "about": MAIN}],
    )


def test_undefined_before_template_syntax_error(scenario):
    scenario.write(
        "main.plain",
        "{{ name }}\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        '{% include "broken.plain" %}\n',
    )
    scenario.write("broken.plain", "It is {% if %} broken.\n")
    scenario.check_findings(
        scenario.read(),
        [{"name": "undefined-liquid-variable", "fields": {"template": "main"}, "about": MAIN}],
    )


def test_undefined_before_missing_template(scenario):
    scenario.write(
        "main.plain",
        "{{ name }}\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        '{% include "missing.plain" %}\n',
    )
    scenario.check_findings(
        scenario.read(),
        [{"name": "undefined-liquid-variable", "fields": {"template": "main"}, "about": MAIN}],
    )


def test_missing_template_before_undefined(scenario):
    scenario.write(
        "main.plain",
        '{% include "missing.plain" %}\n'
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point. It is named {{ name }}.\n",
    )
    scenario.check_findings(
        scenario.read(),
        [{"name": "included-template-not-found", "fields": {"template": "missing.plain"}, "about": MAIN}],
    )
