# conformance tests of module-structure:list-items
from plain_parser import read_module

IMPL = "- :Implementation: is built from this module alone.\n"
FS = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
OK = "***implementation reqs***\n\n" + IMPL + "\n" + FS


def _run(tmp_path, main, extra=None):
    for n, t in (extra or {}).items():
        (tmp_path / n).write_text(t)
    return read_module(str(tmp_path / "main.plain"), main, [str(tmp_path)])


def _key(t):
    return repr(t)


def _check(res, expected, with_line=False):
    got = []
    for f in res.findings:
        e = (f.name, f.fields, f.about)
        if with_line:
            e += (f.line,)
        got.append(e)
    exp = []
    for n, fl, ab, *ln in expected:
        exp.append((n, fl, ab) + tuple(ln))
    assert sorted(got, key=_key) == sorted(exp, key=_key), (got, exp)


def _f(name, fields, section=None, item=None, line=None):
    about = {"file": "main.plain"}
    if section:
        about["section"] = section
    if item:
        about["item"] = item
    return (name, fields, about) + ((line,) if line is not None else ())


# conformance scenario items-of-one-list of module-structure:list-items
def test_items_of_one_list(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + "\n- :Implementation: has no dependencies.\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
        "It starts the program.\n\n:Implementation: exits when done.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == []
    assert res.tree == {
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
    }, res.tree


# conformance scenario item-code-variables of module-structure:list-items
def test_item_code_variables(tmp_path):
    names = "abcdefghijk"
    assigns = "".join('{%% assign %s = "%d" %%}' % (n, i + 1) for i, n in enumerate(names))
    outs = ", ".join("{{ %s | code_variable }}" % n for n in names)
    main = (
        assigns + "\n***implementation reqs***\n\n- :Implementation: reads " + outs + ".\n\n"
        "***functional specs***\n\n# entry-point\n:Implementation: runs {{ a | code_variable }}.\n"
    )
    res = _run(tmp_path, main)
    assert res.findings == []
    cvs = [{"name": n, "value": str(i + 1)} for i, n in enumerate(names)]
    assert res.tree == {
        "implementation reqs": [
            {
                "markdown": "- :Implementation: reads "
                + ", ".join("{{ %s }}" % n for n in names)
                + ".",
                "code_variables": cvs,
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
    }, res.tree


# conformance scenario html-block-in-section of module-structure:list-items
def test_html_block_in_section(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + "\n<div>\n*Notes.*\n</div>\n\n"
        "Stray <b>x</b> text.\n\n" + FS
    )
    _check(
        _run(tmp_path, main),
        [
            _f("block-outside-functional-specs", {"raw": "<div>\n*Notes.*\n</div>"}, "implementation reqs"),
            _f("text-outside-functional-specs", {"raw": "Stray <b>x</b> text."}, "implementation reqs"),
        ],
    )


# conformance scenario paragraph-before-section of module-structure:list-items
def test_paragraph_before_section(tmp_path):
    main = '{% assign c = "x" %}\nStray {{ c | code_variable }} text.\n\n' + OK
    res = _run(tmp_path, main)
    _check(res, [_f("text-outside-functional-specs", {"raw": "Stray x text."})])
    for f in res.findings:
        assert set(f.about) == {"file"}, f.about


# conformance scenario list-before-section of module-structure:list-items
def test_list_before_section(tmp_path):
    main = "- Stray item.\n  - Nested.\n  -\n\n" + OK
    _check(
        _run(tmp_path, main),
        [
            _f("list-before-first-section", {"raw": "Stray item.Nested."}),
            _f("list-item-empty-or-starts-with-comment", {}),
        ],
    )


# conformance scenario fence-in-section of module-structure:list-items
def test_fence_in_section(tmp_path):
    main = "***implementation reqs***\n\n" + IMPL + "\n```\ncode\n```\n\n" + FS
    _check(
        _run(tmp_path, main),
        [_f("block-outside-functional-specs", {"raw": "code"}, "implementation reqs")],
    )


# conformance scenario thematic-break-in-section of module-structure:list-items
def test_thematic_break_in_section(tmp_path):
    main = "***implementation reqs***\n\n" + IMPL + "\n[notes]: notes.md\n\n---\n\n" + FS
    _check(
        _run(tmp_path, main),
        [_f("block-outside-functional-specs", {"raw": ""}, "implementation reqs")],
    )


# conformance scenario underscore-marker-not-a-section of module-structure:list-items
def test_underscore_marker_not_a_section(tmp_path):
    main = "***implementation reqs***\n\n" + IMPL + "\n___implementation reqs___\n\n" + FS
    _check(
        _run(tmp_path, main),
        [_f("text-outside-functional-specs", {"raw": "implementation reqs"}, "implementation reqs")],
    )


# conformance scenario unclosed-frontmatter-is-body of module-structure:list-items
def test_unclosed_frontmatter_is_body(tmp_path):
    main = "---\ndescription: The source module.\n\n" + OK
    _check(
        _run(tmp_path, main),
        [
            _f("block-outside-functional-specs", {"raw": ""}),
            _f("text-outside-functional-specs", {"raw": "description: The source module."}),
        ],
    )


# conformance scenario each-faulty-item-reported of module-structure:list-items
def test_each_faulty_item_reported(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + "- > A note.\n  - More.\n\n> -\n\n"
        "* :Implementation: keeps no state.\n*\n* :Implementation: logs nothing.\n  - > A nested note.\n\n"
        "***test reqs***\n\n- :Implementation: is tested.\n- > A test note.\n\n" + FS
    )
    e = "list-item-empty-or-starts-with-comment"
    _check(
        _run(tmp_path, main),
        [
            _f(e, {}, "implementation reqs", 2),
            _f(e, {}, "implementation reqs", 4),
            _f(e, {}, "implementation reqs", 5),
            _f(e, {}, "test reqs", 2),
        ],
    )


# conformance scenario misspelled-markers-only of module-structure:list-items
def test_misspelled_markers_only(tmp_path):
    main = (
        "***implementation req***\n\n" + IMPL + "\n***functional spec***\n\nStray text.\n"
    )
    _check(
        _run(tmp_path, main),
        [
            _f("unknown-section", {"heading": "implementation req"}),
            _f("unknown-section", {"heading": "functional spec"}),
        ],
    )


# conformance scenario misspelled-functional-specs-marker of module-structure:list-items
def test_misspelled_functional_specs_marker(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + "\n***functional spec***\n\n"
        "# entry-point\n:Implementation: has an entry point.\n\n"
        "# second-step\n:Implementation: does a second step.\n  - > A note.\n\n"
        "***test reqs***\n\n- :Implementation: is tested.\n\nStray text.\n"
    )
    _check(
        _run(tmp_path, main),
        [
            _f("unknown-section", {"heading": "functional spec"}, "implementation reqs"),
            _f("list-item-empty-or-starts-with-comment", {}),
            _f("text-outside-functional-specs", {"raw": "Stray text."}, "test reqs"),
        ],
    )


# conformance scenario line-of-include-in-for of module-structure:list-items
def test_line_of_include_in_for(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + '{% for n in (1..2) %}\n{% include "note.plain" %}\n'
        "{% endfor %}\n\n" + FS
    )
    res = _run(tmp_path, main, {"note.plain": "\nStray text.\n"})
    f = _f("text-outside-functional-specs", {"raw": "Stray text."}, "implementation reqs", None, 5)
    _check(res, [f, f], with_line=True)


# conformance scenario line-after-comment of module-structure:list-items
def test_line_after_comment(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + '{% assign word = "Stray output." %}\n'
        "{% comment %}\nStray text.\n{% endcomment %}{{ word }}\n\nStray text.\n"
        "{% capture note %}A note.\nMore.{% endcapture %}\n\nLate text.\n\n" + FS
    )
    s = "implementation reqs"
    _check(
        _run(tmp_path, main),
        [
            _f("text-outside-functional-specs", {"raw": "Stray output."}, s, None, 7),
            _f("text-outside-functional-specs", {"raw": "Stray text."}, s, None, 9),
            _f("text-outside-functional-specs", {"raw": "Late text."}, s, None, 13),
        ],
        with_line=True,
    )


# conformance scenario line-inside-raw of module-structure:list-items
def test_line_inside_raw(tmp_path):
    main = (
        "***implementation reqs***\n\n" + IMPL + "\n{% raw %}\nStray {{ text }}.\n{% endraw %}\n\n" + FS
    )
    _check(
        _run(tmp_path, main),
        [_f("text-outside-functional-specs", {"raw": "Stray {{ text }}."}, "implementation reqs", None, 6)],
        with_line=True,
    )
