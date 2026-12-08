# conformance tests of text:liquid-rendering
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _norm(t):
    return [l.rstrip(" \t") for l in t.split("\n")]


def _found(res):
    # fields marked `from` (engine_message, line, column, yaml_error) are never compared
    skip = {"engine_message", "line", "column", "yaml_error"}
    return [
        (f.name, {k: v for k, v in f.fields.items() if k not in skip}, f.about)
        for f in res.findings
    ]


def _check_text(res, expected):
    assert res.findings == [], res.findings
    assert _norm(res.text) == _norm(expected), (res.text, expected)


def _check_one(tmp_path, body, name, line=None):
    res = _read(tmp_path, body)
    tpl = {"template": "main"}
    assert _found(res) == [(name, tpl, {"file": "main.plain"})], res.findings
    if line is not None:
        assert res.findings[0].line == line, res.findings
    return res


# conformance scenario liquid-builds-sections of text:liquid-rendering
def test_liquid_builds_sections(tmp_path):
    src = (
        '{% assign tested = true %}\n{% assign second = "step-2" %}\n'
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "{% if tested %}***test reqs***\n\n- :Implementation: is tested.\n{% endif %}\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n\n"
        "# {{ second }}\n:Implementation: does the second step.\n"
    )
    exp = (
        "\n\n***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "***test reqs***\n\n- :Implementation: is tested.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n\n"
        "# step-2\n:Implementation: does the second step.\n"
    )
    _check_text(_read(tmp_path, src), exp)


# conformance scenario tag-lines-stay of text:liquid-rendering
def test_tag_lines_stay(tmp_path):
    src = WF + "  {% assign y = 2 %}  Shown.\n  {% assign x = 1 %}\n {% if false %}\nHidden.\n {% endif %}\n"
    _check_text(_read(tmp_path, src), WF + "    Shown.\n\n\n")


# conformance scenario undefined-variable-false-in-if of text:liquid-rendering
def test_undefined_false_in_if(tmp_path):
    src = WF + "It is {% if name %}named {{ name }}{% else %}unnamed{% endif %}.\n"
    _check_text(_read(tmp_path, src), WF + "It is unnamed.\n")


# conformance scenario undefined-variable-false-in-unless of text:liquid-rendering
def test_undefined_false_in_unless(tmp_path):
    src = WF + "It is {% unless name %}unnamed{% endunless %}.\n"
    _check_text(_read(tmp_path, src), WF + "It is unnamed.\n")


# conformance scenario undefined-variable-false-in-elsif of text:liquid-rendering
def test_undefined_false_in_elsif(tmp_path):
    src = WF + "It is {% if false %}named{% elsif name %}named{% else %}unnamed{% endif %}.\n"
    _check_text(_read(tmp_path, src), WF + "It is unnamed.\n")


# conformance scenario unknown-filter of text:liquid-rendering
def test_unknown_filter(tmp_path):
    _check_one(tmp_path, WF + 'It is {{ "x" | nosuch }}.\n', "invalid-liquid")


# conformance scenario code-variable-with-argument of text:liquid-rendering
def test_code_variable_with_argument(tmp_path):
    _check_one(tmp_path, WF + '{% assign f = "app.py" %}It runs {{ f | code_variable: "x" }}.\n', "invalid-liquid")


# conformance scenario prohibited-chars-with-variable-argument of text:liquid-rendering
def test_prohibited_chars_variable_argument(tmp_path):
    src = WF + '{% assign c = "-" %}{% assign f = "app.py" %}It runs {{ f | prohibited_chars: c }}.\n'
    _check_one(tmp_path, src, "invalid-liquid")


# conformance scenario prohibited-chars-without-argument of text:liquid-rendering
def test_prohibited_chars_without_argument(tmp_path):
    _check_one(tmp_path, WF + '{% if false %}{{ "x" | prohibited_chars }}{% endif %}\n', "invalid-liquid")


# conformance scenario prohibited-chars-with-keyword-argument of text:liquid-rendering
def test_prohibited_chars_keyword_argument(tmp_path):
    src = WF + '{% assign f = "app.py" %}It runs {{ f | prohibited_chars: c: "-" }}.\n'
    _check_one(tmp_path, src, "invalid-liquid")


# conformance scenario prohibited-chars-with-number-argument of text:liquid-rendering
def test_prohibited_chars_number_argument(tmp_path):
    src = WF + '{% assign f = "app.py" %}It runs {{ f | prohibited_chars: 3 }}.\n'
    _check_one(tmp_path, src, "invalid-liquid")


# conformance scenario undefined-variable of text:liquid-rendering
def test_undefined_variable(tmp_path):
    _check_one(tmp_path, WF + "It is named {{ name }}.\n", "undefined-liquid-variable")


# conformance scenario undefined-variable-in-for of text:liquid-rendering
def test_undefined_variable_in_for(tmp_path):
    src = WF + "\n{% for n in names %}{{ n }}{% endfor %}\n"
    _check_one(tmp_path, src, "undefined-liquid-variable")


# conformance scenario liquid-syntax-error of text:liquid-rendering
def test_liquid_syntax_error(tmp_path):
    _check_one(tmp_path, WF + "It is {% if %}\n", "invalid-liquid")


# conformance scenario unclosed-output of text:liquid-rendering
def test_unclosed_output(tmp_path):
    _check_one(tmp_path, WF + "It is {{ name\n", "invalid-liquid")


# conformance scenario unknown-filter-in-branch-not-run of text:liquid-rendering
def test_unknown_filter_in_branch_not_run(tmp_path):
    _check_one(tmp_path, WF + 'It is {% if false %}{{ "x" | nosuch }}{% endif %}.\n', "invalid-liquid")


# conformance scenario invalid-yaml-and-liquid-syntax-error of text:liquid-rendering
def test_invalid_yaml_and_liquid_syntax_error(tmp_path):
    src = (
        "---\ndescription: [unclosed\n---\n***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n\n***functional specs***\n\n"
        "# entry-point\n:Implementation: has an entry point. {% if %}\n"
    )
    res = _read(tmp_path, src)
    got = sorted((f.name, f.about["file"]) for f in res.findings)
    assert got == [("frontmatter-not-yaml", "main.plain"), ("invalid-liquid", "main.plain")], res.findings
    by = {f.name: f for f in res.findings}
    assert by["frontmatter-not-yaml"].fields.get("yaml_error"), res.findings
    assert {k: v for k, v in by["frontmatter-not-yaml"].fields.items() if k != "yaml_error"} == {}
    assert by["invalid-liquid"].fields["template"] == "main", res.findings


# conformance scenario undefined-variable-line of text:liquid-rendering
def test_undefined_variable_line(tmp_path):
    src = (
        "---\ndescription: A module.\n---\n\n***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n- It reads {{ nope }}.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    _check_one(tmp_path, src, "undefined-liquid-variable", line=8)
