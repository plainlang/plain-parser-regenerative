# conformance tests of text:frontmatter
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _f(res):
    # `from` fields (yaml_error) are asserted by presence alone
    out = []
    for f in res.findings:
        fields = dict(f.fields)
        if f.name == "frontmatter-not-yaml":
            assert "yaml_error" in fields, f
            del fields["yaml_error"]
        out.append((f.name, fields, f.about))
    return out


def _lines(t):
    return [l.rstrip(" \t") for l in t.splitlines()]


# conformance scenario empty-frontmatter of text:frontmatter
def test_empty_frontmatter(tmp_path):
    res = _read(tmp_path, "---\n---\n" + WF)
    assert res.findings == []
    assert _lines(res.text) == _lines("\n\n" + WF)


# conformance scenario blank-lines-before-frontmatter of text:frontmatter
def test_blank_lines_before_frontmatter(tmp_path):
    res = _read(tmp_path, "\n\n---\ndescription: The source module.\n---\n" + WF)
    assert res.findings == []
    assert _lines(res.text) == _lines("\n" * 5 + WF)


# conformance scenario scalars-are-text of text:frontmatter
def test_scalars_are_text(tmp_path):
    res = _read(tmp_path, "---\nplain: 0.4\ndescription: yes\ncount: !!int 3\n---\n" + WF)
    assert res.findings == []
    assert res.frontmatter == {"plain": "0.4", "description": "yes", "count": "3"}


# conformance scenario frontmatter-not-liquid of text:frontmatter
def test_frontmatter_not_liquid(tmp_path):
    res = _read(tmp_path, "---\ndescription: Uses {{ name }} in text.\n---\n" + WF)
    assert res.findings == []
    assert res.frontmatter == {"description": "Uses {{ name }} in text."}


# conformance scenario dashes-in-body-are-not-frontmatter of text:frontmatter
def test_dashes_in_body(tmp_path):
    text = WF + "\n---\n\nNotes.\n\n---\n\nMore.\n"
    res = _read(tmp_path, text)
    assert res.findings == []
    assert _lines(res.text) == _lines(text)


# conformance scenario invalid-yaml of text:frontmatter
def test_invalid_yaml(tmp_path):
    res = _read(tmp_path, "---\ndescription: [unclosed\n---\n" + WF)
    assert _f(res) == [("frontmatter-not-yaml", {}, {"file": "main.plain"})], res.findings


# conformance scenario duplicate-key of text:frontmatter
def test_duplicate_key(tmp_path):
    res = _read(tmp_path, "---\ndescription: The source module.\ndescription: Again.\n---\n" + WF)
    assert _f(res) == [("frontmatter-not-yaml", {}, {"file": "main.plain"})], res.findings


# conformance scenario frontmatter-not-mapping of text:frontmatter
def test_frontmatter_not_mapping(tmp_path):
    res = _read(tmp_path, "---\n- requires\n- base\n---\n" + WF)
    assert _f(res) == [("frontmatter-not-mapping", {}, {"file": "main.plain"})], res.findings


# conformance scenario base64-and-invalid-yaml of text:frontmatter
def test_base64_and_invalid_yaml(tmp_path):
    text = ("---\ndescription: [unclosed\n---\n" + WF)[:-1] + " " + "A" * 8192 + "\n"
    res = _read(tmp_path, text)
    got = sorted(_f(res), key=lambda x: x[0])
    assert got == [
        ("base64-data-in-plain-file", {"length": 8192}, {"file": "main.plain"}),
        ("frontmatter-not-yaml", {}, {"file": "main.plain"}),
    ], res.findings
