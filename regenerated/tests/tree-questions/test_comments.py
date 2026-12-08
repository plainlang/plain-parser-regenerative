# conformance tests of module-structure:comments
from plain_parser import read_module

IMPL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
FS = "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"


def _read(tmp_path, text, extra=None):
    for name, body in (extra or {}).items():
        (tmp_path / name).write_text(body)
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _found(res, line=False):
    out = []
    for f in res.findings:
        t = (f.name, sorted(f.fields.items()), sorted(f.about.items()))
        out.append(t + (f.line,) if line else t)
    return sorted(out, key=repr)


def _exp(name, fields, about, line=None):
    t = (name, sorted(fields.items()), sorted(about.items()))
    return t if line is None else t + (line,)


SPEC_ITEM = {
    "id": "entry-point",
    "markdown": ":Implementation: has an entry point.",
    "linked_resources": [],
    "conformance_tests": [],
    "acceptance_tests": [],
}


# conformance scenario comments-outside-functionalities of module-structure:comments
def test_comments_outside_functionalities(tmp_path):
    text = (
        "> First comment.\n\n***implementation reqs***\n\n"
        "- :Implementation: is built from this module alone.\n\n> Second comment.\n\n"
        "***functional specs***\n\n> Third comment.\n\n# entry-point\n"
        ":Implementation: has an entry point.\n"
    )
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree == {
        "implementation reqs": [
            {"markdown": "- :Implementation: is built from this module alone."}
        ],
        "functional specs": [SPEC_ITEM],
    }


# conformance scenario comment-in-item of module-structure:comments
def test_comment_in_item(tmp_path):
    text = (
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n"
        "  > A comment.\n\n\n" + FS
    )
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree["implementation reqs"] == [
        {"markdown": "- :Implementation: is built from this module alone."}
    ]


# conformance scenario comment-above-heading of module-structure:comments
def test_comment_above_heading(tmp_path):
    text = (
        IMPL
        + "***functional specs***\n\n> Why it exists.\n# entry-point\n"
        ":Implementation: has an entry point.\n\n> A note.\n<div>Kept.</div>\n"
    )
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree["functional specs"] == [
        dict(SPEC_ITEM, markdown=":Implementation: has an entry point.\n\n<div>Kept.</div>")
    ]


# conformance scenario gt-in-code-block-is-code of module-structure:comments
def test_gt_in_code_block_is_code(tmp_path):
    text = IMPL + FS + "\n```\n> not a comment\n```\n"
    res = _read(tmp_path, text)
    assert res.findings == []
    assert res.tree["functional specs"] == [
        dict(
            SPEC_ITEM,
            markdown=":Implementation: has an entry point.\n\n```\n> not a comment\n```",
        )
    ]


# conformance scenario comment-lazy-line-in-body of module-structure:comments
def test_comment_lazy_line_in_body(tmp_path):
    text = (
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n"
        "- > A note.\nIt goes on.\n\n" + FS + "\n> > A comment.\nIt continues the comment.\n"
        "And again.\n\n:Implementation: has a second paragraph.\n"
    )
    res = _read(tmp_path, text)
    ir = {"file": "main.plain", "section": "implementation reqs", "item": 2}
    fa = {"file": "main.plain", "section": "functional specs", "func_id": "entry-point"}
    assert _found(res) == sorted(
        [
            _exp("line-joined-to-comment", {}, fa),
            _exp("list-item-empty-or-starts-with-comment", {}, ir),
            _exp("line-joined-to-comment", {}, ir),
        ],
        key=repr,
    )


# conformance scenario marker-after-comment-line of module-structure:comments
def test_marker_after_comment_line(tmp_path):
    text = IMPL + "> A comment.\n***test reqs***\n\n" + FS
    res = _read(tmp_path, text)
    assert _found(res) == [
        _exp(
            "line-joined-to-comment",
            {},
            {"file": "main.plain", "section": "implementation reqs"},
        )
    ]


# conformance scenario comment-only-body of module-structure:comments
def test_comment_only_body(tmp_path):
    text = IMPL + "***functional specs***\n\n# entry-point\n> A comment.\n"
    res = _read(tmp_path, text)
    assert _found(res) == [
        _exp(
            "functionality-without-body",
            {"func_id": "entry-point"},
            {"file": "main.plain", "section": "functional specs", "func_id": "entry-point"},
        )
    ]


# conformance scenario line-below-include of module-structure:comments
def test_line_below_include(tmp_path):
    text = (
        '---\ndescription: Reqs.\nplain: "0.4"\n---\n***implementation reqs***\n\n'
        '{% include "reqs.plain" %}\n\nStray text.\n\n-\n- > A note.\n\n'
        "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n\n"
        "> > A comment.\nIt continues the comment.\n\n<details>\n# second-step\n"
    )
    reqs = (
        "- :Implementation: is built from this module alone.\n"
        "- :Implementation: is tested.\n- :Implementation: is fast.\n"
    )
    res = _read(tmp_path, text, {"reqs.plain": reqs})
    ir = {"file": "main.plain", "section": "implementation reqs"}
    fa = {"file": "main.plain", "section": "functional specs", "func_id": "entry-point"}
    exp = [
        _exp("text-outside-functional-specs", {"raw": "Stray text."}, ir, 9),
        _exp("list-item-empty-or-starts-with-comment", {}, dict(ir, item=4), 11),
        _exp("list-item-empty-or-starts-with-comment", {}, dict(ir, item=5), 12),
        _exp("line-joined-to-comment", {}, fa, 20),
        _exp("line-inside-html-block", {}, fa, 23),
    ]
    assert _found(res, line=True) == sorted(exp, key=repr)


# acceptance scenario misspelled-marker-after-comment-line of module-structure:comments
def test_misspelled_marker_after_comment_line(tmp_path):
    text = IMPL + "> A comment.\n***test req***\n\n" + FS
    res = _read(tmp_path, text)
    assert _found(res) == [
        _exp(
            "line-joined-to-comment",
            {},
            {"file": "main.plain", "section": "implementation reqs"},
        )
    ]
