# conformance tests of text:code-variables
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, main, files=None):
    for name, content in (files or {}).items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


def _cv(res):
    assert res.findings == [], res.findings
    for c in res.code_variables:
        assert set(c) == {"placeholder", "name", "value"}, c
    return [(c["name"], c["value"]) for c in res.code_variables]


def _norm(t):
    return [l.rstrip(" \t") for l in t.split("\n")]


# conformance scenario code-variable-recorded of text:code-variables
def test_code_variable_recorded(tmp_path):
    res = _run(tmp_path, WF + '\n{% assign name = "Main" %}\nThe class is named {{ name | code_variable }}.\n')
    assert _cv(res) == [("name", "Main")]


# conformance scenario value-as-liquid-prints-it of text:code-variables
def test_value_as_liquid_prints_it(tmp_path):
    res = _run(tmp_path, WF + "\n{% assign parts = true %}\nIt is {{ parts | code_variable }}.\n")
    assert _cv(res) == [("parts", "true")]


# conformance scenario included-code-variables-recorded of text:code-variables
def test_included_code_variables_recorded(tmp_path):
    main = 'The entry file is {% include "entry.liquid", lang: "python", main_file: "app.py", folder: "src" %}.\n'
    res = _run(tmp_path, WF + main,
               {"entry.liquid": "{{ main_file | code_variable }} in {{ folder | code_variable }}\n"})
    assert _cv(res) == [("main_file", "app.py"), ("folder", "src")]


# conformance scenario other-uses-record-nothing of text:code-variables
def test_other_uses_record_nothing(tmp_path):
    body = (
        '\n{% assign f = "app.py" %}\n{% assign x = f | code_variable %}\n'
        '{% assign parts = "app.py,b.py" | split: "," %}\n'
        '{% assign quoted = "{{ f | code_variable }}" %}\n'
        'Literal {{ "lit.py" | code_variable }}.\n'
        "Upper {{ f | upcase | code_variable }}.\n"
        "After {{ f | code_variable | upcase }}.\n"
        "Echo {% echo f | code_variable %}.\n"
        "Assigned {{ x }}.\n"
        "Indexed {{ parts[0] | code_variable }}.\n"
        "Quoted {{ quoted }}.\n"
    )
    exp = WF + "\n" * 5 + (
        "Literal lit.py.\nUpper APP.PY.\nAfter APP.PY.\nEcho app.py.\n"
        "Assigned app.py.\nIndexed app.py.\nQuoted {{ f | code_variable }}.\n"
    )
    res = _run(tmp_path, WF + body)
    assert res.findings == [], res.findings
    assert _norm(res.text) == _norm(exp), (res.text, exp)


# conformance scenario code-variable-in-raw-kept of text:code-variables
def test_code_variable_in_raw_kept(tmp_path):
    body = '\n{% assign f = "app.py" %}\n{% raw %}\nKeep {{ f | code_variable }} as written.\n{% endraw %}\n'
    res = _run(tmp_path, WF + body)
    assert _cv(res) == []


# conformance scenario placeholder-per-output of text:code-variables
def test_placeholder_per_output(tmp_path):
    res = _run(tmp_path, WF + '\n{% assign name = "Main" %}\nThe class {{ name | code_variable }} extends {{ name | code_variable }}.\n')
    assert _cv(res) == [("name", "Main"), ("name", "Main")]


# conformance scenario prohibited-chars-twice-records-nothing of text:code-variables
def test_prohibited_chars_twice_records_nothing(tmp_path):
    body = '\n{% assign f = "app.py" %}\nTwice {{ f | prohibited_chars: "-" | prohibited_chars: " " | code_variable }}.\n'
    res = _run(tmp_path, WF + body)
    assert res.findings == [], res.findings
    assert _norm(res.text) == _norm(WF + "\n\nTwice app.py.\n"), res.text
