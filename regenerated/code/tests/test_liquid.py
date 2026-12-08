from pathlib import Path

from plain_parser import read_module

DATA = Path(__file__).parent / "data"
WELL = (DATA / "well-formed.plain").read_text()
DIRS = [str(DATA / "tpl")]


def read(text, dirs=DIRS):
    return read_module("main.plain", WELL + text, dirs)


def one(r):
    assert len(r.findings) == 1
    f = r.findings[0]
    return f.name, f.fields, f.about


def test_plain_render_and_vars():
    r = read('{% assign a = "x" %}\n{{ a }}\n{% if a %}yes{% else %}no{% endif %}\n')
    assert r.findings == []
    assert r.text.endswith("\nx\nyes\n")


def test_assign_removes_only_itself():
    r = read("a {% assign q = 1 %} b")
    assert r.text.endswith("a  b")


def test_filters_pass_and_validate():
    assert read("{{ 'a' | code_variable }}{{ 'a' | prohibited_chars: 'x' | code_variable }}").findings == []
    for bad in ("{{ 'a' | code_variable: 'x' }}", "{{ 'a' | prohibited_chars }}"):
        n, f, a = one(read(bad))
        assert n == "invalid-liquid" and a == {"file": "main.plain"}
        assert f["template"] == "main"


def test_undefined_variable():
    r = read("{{ nope }}")
    n, f, a = one(r)
    assert n == "undefined-liquid-variable" and f["template"] == "main"
    assert r.text is None
    assert read("{% if nope %}a{% else %}b{% endif %}").text.endswith("b")


def test_unknown_filter_even_in_dead_branch():
    n, f, _ = one(read("{% if false %}{{ 'x' | nosuch }}{% endif %}"))
    assert n == "invalid-liquid" and "line" in f and "column" in f


def test_raw_and_comment_unchecked():
    r = read("{% raw %}{{ nope }}{% endraw %}{% comment %}{{{ {% endcomment %}")
    assert r.findings == [] and "{{ nope }}" in r.text


def test_render_error():
    n, f, _ = one(read("{{ 1 | divided_by: 0 }}"))
    assert n == "liquid-render-error"


def test_include_indent_and_trim():
    r = read("  {% include 'multi.txt', v: 'q' %}!\n")
    assert r.findings == []
    assert r.text.endswith("  one\n  two q!\n")
    assert r.included_templates == {"multi.txt": "one\ntwo {{ v }}\n\n\n"}


def test_include_quote_line_untouched():
    r = read("> {% include 'missing' %}\n")
    assert r.findings == [] and r.text.endswith("> {% include 'missing' %}\n")


def test_include_not_found():
    n, f, _ = one(read("{% include 'missing' %}"))
    assert n == "included-template-not-found" and f["template"] == "missing"


def test_include_errors():
    n, f, _ = one(read("x\n{% include 'bad.txt' %}"))
    assert n == "invalid-liquid" and f["template"] == str(DATA / "tpl" / "bad.txt")
    n, f, _ = one(read("{% include 'undef.txt' %}"))
    assert n == "undefined-liquid-variable"
    r = read("{% include 'utf.txt' %}")
    assert one(r)[0] == "template-not-utf8" and r.text is None


def test_include_scope_and_first_dir():
    r = read("{% assign v = 'outer' %}{% include 'multi.txt', v: 'in' %}{{ v }}")
    assert r.text.endswith("one\ntwo inouter")
    r = read("{% include 'asg.txt' %}{{ shared }}")
    assert r.text.endswith("his")
    r = read("{% assign v = 1 %}{% include 'multi.txt' %}", [str(DATA / "none"), *DIRS])
    assert r.findings == [] and "one" in r.text


def test_code_variable_placeholders():
    r = read("{% assign a = 'x' %}{{ a | code_variable }} {{ 'v' | code_variable }} {{ a }}")
    assert r.findings == []
    cv = r.code_variables
    assert [(c["name"], c["value"]) for c in cv] == [("a", "x")]
    assert cv[0]["placeholder"].isalnum()
    assert r.text.count(cv[0]["placeholder"]) == 1
    assert r.text.endswith(cv[0]["placeholder"] + " v x")


def test_code_variable_after_prohibited_chars():
    r = read("{% assign a = 'ok' %}{{ a | prohibited_chars: '!?' | code_variable }}")
    assert r.code_variables[0]["value"] == "ok"


def test_prohibited_chars_fails():
    r = read("{% assign a = 'ab!?' %}{{ a | prohibited_chars: '?!' }}")
    n, f, a = one(r)
    assert n == "prohibited-character-in-value"
    assert f == {"character": "?", "value": "ab!?"}
    assert a == {"file": "main.plain"}
    assert r.text is None
