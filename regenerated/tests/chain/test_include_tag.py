# conformance tests of text:include-tag
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _run(tmp_path, main, files=None, raw=None):
    for name, content in (files or {}).items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    for name, content in (raw or {}).items():
        (tmp_path / name).write_bytes(content)
    dirs = [str(tmp_path)]
    if (tmp_path / "templates").is_dir():
        dirs.append(str(tmp_path / "templates"))
    return read_module(str(tmp_path / "main.plain"), main, dirs)


def _norm(t):
    return [l.rstrip(" \t") for l in t.split("\n")]


def _ok(res, text=None, templates=None):
    assert res.findings == [], res.findings
    if text is not None:
        assert _norm(res.text) == _norm(text), (res.text, text)
    if templates is not None:
        assert res.included_templates == templates, res.included_templates


def _one(res, name, template, about=None):
    skip = {"engine_message", "line", "column"}
    got = [
        (f.name, {k: v for k, v in f.fields.items() if k not in skip}, f.about)
        for f in res.findings
    ]
    assert got == [(name, {"template": template}, about or {"file": "main.plain"})], res.findings


# conformance scenario include-renders-template of text:include-tag
def test_include_renders_template(tmp_path):
    t = "- :Implementation: is tested.\n- :Implementation: is fast.\n"
    res = _run(tmp_path, WF + '{% include "reqs.plain" %}\n', {"reqs.plain": t})
    _ok(res, templates={"reqs.plain": t})


# conformance scenario include-trailing-whitespace-dropped of text:include-tag
def test_include_trailing_whitespace_dropped(tmp_path):
    res = _run(tmp_path, WF + 'It is built from {% include "words.plain", rest: "alone   " %}.\n',
               {"words.plain": "this module {{ rest }}\n\n"})
    _ok(res, WF + "It is built from this module alone   .\n")


# conformance scenario include-after-list-marker of text:include-tag
def test_include_after_list_marker(tmp_path):
    res = _run(tmp_path, WF + '\n- It does\n  - {% include "steps.plain" %}\n',
               {"steps.plain": "first\nsecond\nthird\n"})
    _ok(res, WF + "\n- It does\n  - first\n  second\n  third\n")


# conformance scenario include-keeps-backslash-n of text:include-tag
def test_include_keeps_backslash_n(tmp_path):
    res = _run(tmp_path, WF + '\n  {% include "quote.plain" %}\n',
               {"quote.plain": 'Write "a\\nb".\nDone.\n'})
    _ok(res, WF + '\n  Write "a\\nb".\n  Done.\n')


# conformance scenario include-value-lines-indented of text:include-tag
def test_include_value_lines_indented(tmp_path):
    main = WF + '\n- It prints\n  {% include "value.plain", text: "two lines\n\nof text" %}\n'
    res = _run(tmp_path, main, {"value.plain": "{{ text }}\n"})
    _ok(res, WF + "\n- It prints\n  two lines\n\n  of text\n")


# conformance scenario include-nested-indented of text:include-tag
def test_include_nested_indented(tmp_path):
    res = _run(tmp_path, WF + '\n  {% include "outer.plain" %}\n',
               {"outer.plain": 'It lists:\n  {% include "inner.plain" %}\n', "inner.plain": "one\ntwo\n"})
    _ok(res, WF + "\n  It lists:\n    one\n    two\n")


# conformance scenario include-optional-argument-left-out of text:include-tag
def test_include_optional_argument_left_out(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "title.plain" %}\n',
               {"title.plain": "{% if title %}Title: {{ title }}{% else %}untitled{% endif %}\n"})
    _ok(res, WF + "\nuntitled\n")


# conformance scenario include-sees-module-variables of text:include-tag
def test_include_sees_module_variables(tmp_path):
    res = _run(tmp_path, WF + '\n{% assign product = "Board" %}\n{% include "name.plain" %}\n',
               {"name.plain": "It names {{ product }}.\n"})
    _ok(res, WF + "\n\nIt names Board.\n")


# conformance scenario include-argument-hides-variable of text:include-tag
def test_include_argument_hides_variable(tmp_path):
    main = WF + '\n{% assign product = "Board" %}\n{% include "name.plain", product: "Card" %}\nIt is {{ product }}.\n'
    res = _run(tmp_path, main, {"name.plain": "It names {{ product }}.\n"})
    _ok(res, WF + "\n\nIt names Card.\nIt is Board.\n")


# conformance scenario include-assign-stays-visible of text:include-tag
def test_include_assign_stays_visible(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "set.plain" %}\nIt is {{ size }}.\n',
               {"set.plain": '{% assign size = "large" %}\n'})
    _ok(res, WF + "\n\nIt is large.\n")


# conformance scenario include-from-template-dir of text:include-tag
def test_include_from_template_dir(tmp_path):
    t = "- :Implementation: is tested.\n- :Implementation: is fast.\n"
    res = _run(tmp_path, WF + '{% include "reqs.plain" %}\n', {"templates/reqs.plain": t})
    _ok(res, WF + t)


# conformance scenario include-module-directory-first of text:include-tag
def test_include_module_directory_first(tmp_path):
    t = "- :Implementation: is tested.\n- :Implementation: is fast.\n"
    res = _run(tmp_path, WF + '{% include "reqs.plain" %}\n',
               {"reqs.plain": t, "templates/reqs.plain": "- :Implementation: is read from the template directory.\n"})
    _ok(res, WF + t)


# conformance scenario include-on-comment-line of text:include-tag
def test_include_on_comment_line(tmp_path):
    main = WF + '\n{% assign product = "Board" %}\n> It names {{ product }}. {% include "missing.plain" %}\n'
    res = _run(tmp_path, main)
    _ok(res, WF + '\n\n> It names Board. {% include "missing.plain" %}\n')


# conformance scenario include-on-indented-comment-line of text:include-tag
def test_include_on_indented_comment_line(tmp_path):
    head = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n"
    tail = "\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    main = head + '  >{%include "missing.plain"%}\n  {% include "note.plain" %}\n' + tail
    exp = head + '  >{%include "missing.plain"%}\n  > A note. {% include "missing.plain" %}\n' + tail
    res = _run(tmp_path, main, {"note.plain": '> A note. {% include "missing.plain" %}\n'})
    _ok(res, exp)


# conformance scenario missing-template of text:include-tag
def test_missing_template(tmp_path):
    main = WF + '\n{% include "step.plain" %}\n{% include "missing.plain" %}\n'
    _one(_run(tmp_path, main, {"step.plain": "It steps.\n"}), "included-template-not-found", "missing.plain")


# conformance scenario include-gt-mid-line of text:include-tag
def test_include_gt_mid_line(tmp_path):
    main = WF + 'It holds a > b {% include "missing.plain" %}\n'
    _one(_run(tmp_path, main), "included-template-not-found", "missing.plain")


# conformance scenario template-syntax-error of text:include-tag
def test_template_syntax_error(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "broken.plain" %}\n', {"broken.plain": "It is {% if %} broken.\n"})
    _one(res, "invalid-liquid", str(tmp_path) + "/broken.plain")


# conformance scenario template-unknown-filter of text:include-tag
def test_template_unknown_filter(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "broken.plain" %}\n', {"broken.plain": 'It is {{ "x" | nosuch }}.\n'})
    _one(res, "invalid-liquid", str(tmp_path) + "/broken.plain")


# conformance scenario template-dir-syntax-error of text:include-tag
def test_template_dir_syntax_error(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "broken.plain" %}\n',
               {"templates/broken.plain": "It is fine.\nIt is {% if %} broken.\n"})
    _one(res, "invalid-liquid", str(tmp_path) + "/templates/broken.plain")


# conformance scenario template-not-utf8 of text:include-tag
def test_template_not_utf8(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "notes.plain" %}\n', raw={"notes.plain": b"caf\xe9\n"})
    got = [(f.name, {k: v for k, v in f.fields.items() if k != "decode_error"}, f.about) for f in res.findings]
    assert got == [("template-not-utf8", {"template": str(tmp_path) + "/notes.plain"}, {"file": "main.plain"})], res.findings
    assert res.text is None, res.text


# conformance scenario undefined-variable-in-template of text:include-tag
def test_undefined_variable_in_template(tmp_path):
    res = _run(tmp_path, WF + '\n{% include "title.liquid" %}\n', {"title.liquid": "{{ name }}\n"})
    _one(res, "undefined-liquid-variable", str(tmp_path) + "/title.liquid")


ACC_HEAD = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


# acceptance scenario undefined-before-template-syntax-error of text:include-tag
def test_undefined_before_template_syntax_error(tmp_path):
    main = "{{ name }}\n\n" + ACC_HEAD + '\n{% include "broken.plain" %}\n'
    res = _run(tmp_path, main, {"broken.plain": "It is {% if %} broken.\n"})
    _one(res, "undefined-liquid-variable", "main")


# acceptance scenario undefined-before-missing-template of text:include-tag
def test_undefined_before_missing_template(tmp_path):
    main = "{{ name }}\n\n" + ACC_HEAD + '\n{% include "missing.plain" %}\n'
    _one(_run(tmp_path, main), "undefined-liquid-variable", "main")


# acceptance scenario missing-template-before-undefined of text:include-tag
def test_missing_template_before_undefined(tmp_path):
    main = '{% include "missing.plain" %}\n\n' + ACC_HEAD.rstrip("\n") + " It is named {{ name }}.\n"
    _one(_run(tmp_path, main), "included-template-not-found", "missing.plain")
