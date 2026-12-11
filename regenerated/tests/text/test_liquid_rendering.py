"""Conformance tests of the functionality liquid-rendering."""

MAIN = {"file": "main.plain"}


def invalid_liquid():
    return [{"name": "invalid-liquid", "fields": {"template": "main"}, "about": MAIN}]


def undefined_variable():
    return [{"name": "undefined-liquid-variable", "fields": {"template": "main"}, "about": MAIN}]


def test_liquid_builds_sections(scenario):
    result = scenario.read_text_of(
        '{% assign tested = true %}\n'
        '{% assign second = "step-2" %}\n'
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "{% if tested %}***test reqs***\n"
        "\n"
        "- :Implementation: is tested.\n"
        "{% endif %}\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "# {{ second }}\n"
        ":Implementation: does the second step.\n"
    )
    scenario.check_text(
        result,
        "\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***test reqs***\n"
        "\n"
        "- :Implementation: is tested.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
        "\n"
        "# step-2\n"
        ":Implementation: does the second step.\n",
    )
    scenario.check_findings(result, [])


def test_tag_lines_stay(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + "  {% assign y = 2 %}  Shown.\n"
        + "  {% assign x = 1 %}\n"
        + " {% if false %}\n"
        + "Hidden.\n"
        + " {% endif %}\n"
    )
    scenario.check_text(result, scenario.WELL_FORMED + "    Shown.\n\n\n")
    scenario.check_findings(result, [])


def test_undefined_variable_false_in_if(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + "It is {% if name %}named {{ name }}{% else %}unnamed{% endif %}.\n"
    )
    scenario.check_text(result, scenario.WELL_FORMED + "It is unnamed.\n")
    scenario.check_findings(result, [])


def test_undefined_variable_false_in_unless(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "It is {% unless name %}unnamed{% endunless %}.\n")
    scenario.check_text(result, scenario.WELL_FORMED + "It is unnamed.\n")
    scenario.check_findings(result, [])


def test_undefined_variable_false_in_elsif(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + "It is {% if false %}named{% elsif name %}named{% else %}unnamed{% endif %}.\n"
    )
    scenario.check_text(result, scenario.WELL_FORMED + "It is unnamed.\n")
    scenario.check_findings(result, [])


def test_unknown_filter(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + 'It is {{ "x" | nosuch }}.\n')
    scenario.check_findings(result, invalid_liquid())


def test_code_variable_with_argument(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '{% assign f = "app.py" %}It runs {{ f | code_variable: "x" }}.\n'
    )
    scenario.check_findings(result, invalid_liquid())


def test_prohibited_chars_with_variable_argument(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED
        + '{% assign c = "-" %}{% assign f = "app.py" %}It runs {{ f | prohibited_chars: c }}.\n'
    )
    scenario.check_findings(result, invalid_liquid())


def test_prohibited_chars_without_argument(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + '{% if false %}{{ "x" | prohibited_chars }}{% endif %}\n')
    scenario.check_findings(result, invalid_liquid())


def test_prohibited_chars_with_keyword_argument(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '{% assign f = "app.py" %}It runs {{ f | prohibited_chars: c: "-" }}.\n'
    )
    scenario.check_findings(result, invalid_liquid())


def test_prohibited_chars_with_number_argument(scenario):
    result = scenario.read_text_of(
        scenario.WELL_FORMED + '{% assign f = "app.py" %}It runs {{ f | prohibited_chars: 3 }}.\n'
    )
    scenario.check_findings(result, invalid_liquid())


def test_undefined_variable(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "It is named {{ name }}.\n")
    scenario.check_findings(result, undefined_variable())


def test_undefined_variable_in_for(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "\n{% for n in names %}{{ n }}{% endfor %}\n")
    scenario.check_findings(result, undefined_variable())


def test_liquid_syntax_error(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "It is {% if %}\n")
    scenario.check_findings(result, invalid_liquid())


def test_unclosed_output(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + "It is {{ name\n")
    scenario.check_findings(result, invalid_liquid())


def test_unknown_filter_in_branch_not_run(scenario):
    result = scenario.read_text_of(scenario.WELL_FORMED + 'It is {% if false %}{{ "x" | nosuch }}{% endif %}.\n')
    scenario.check_findings(result, invalid_liquid())


def test_invalid_yaml_and_liquid_syntax_error(scenario):
    result = scenario.read_text_of(
        "---\n"
        "description: [unclosed\n"
        "---\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point. {% if %}\n"
    )
    scenario.check_findings(
        result,
        [{"name": "frontmatter-not-yaml", "fields": {}, "about": MAIN}] + invalid_liquid(),
    )


def test_undefined_variable_line(scenario):
    result = scenario.read_text_of(
        "---\n"
        "description: A module.\n"
        "---\n"
        "\n"
        "***implementation reqs***\n"
        "\n"
        "- :Implementation: is built from this module alone.\n"
        "- It reads {{ nope }}.\n"
        "\n"
        "***functional specs***\n"
        "\n"
        "# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    scenario.check_findings(
        result,
        [{"name": "undefined-liquid-variable", "fields": {"template": "main"}, "about": MAIN, "line": 8}],
    )
