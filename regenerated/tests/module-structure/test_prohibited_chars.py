# conformance tests of text:prohibited-chars
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, main, files=None):
    for name, content in (files or {}).items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


# conformance scenario checked-code-variable-recorded of text:prohibited-chars
def test_checked_code_variable_recorded(tmp_path):
    main = WF + 'The entry file is {% include "entry.liquid", main_file: "my_app.py" %}.\n'
    res = _run(tmp_path, main,
               {"entry.liquid": '{{ main_file | prohibited_chars: "-" | code_variable }}\n'})
    assert res.findings == [], res.findings
    assert [(c["name"], c["value"]) for c in res.code_variables] == [("main_file", "my_app.py")]


# conformance scenario true-checked-as-printed of text:prohibited-chars
def test_true_checked_as_printed(tmp_path):
    main = WF + '\n{% assign flag = true %}\nThe flag is {{ flag | prohibited_chars: "T" }}.\n'
    res = _run(tmp_path, main)
    assert res.findings == [], res.findings
    assert [l.rstrip(" \t") for l in res.text.split("\n")] == (WF + "\n\nThe flag is true.\n").split("\n")


# conformance scenario later-character-of-argument of text:prohibited-chars
def test_later_character_of_argument(tmp_path):
    main = WF + '\n{% assign name = "Main Class-Two" %}\nThe class is named {{ name | prohibited_chars: "x- " }}.\n'
    res = _run(tmp_path, main)
    got = [(f.name, f.fields, f.about) for f in res.findings]
    assert got == [("prohibited-character-in-value",
                    {"character": "-", "value": "Main Class-Two"},
                    {"file": "main.plain"})], got
