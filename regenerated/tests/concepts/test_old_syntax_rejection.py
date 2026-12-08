# conformance tests of module-structure:old-syntax-rejection
from plain_parser import read_module

IMPL = "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
ENTRY = "# entry-point\n:Implementation: has an entry point.\n"
FS = {"file": "main.plain", "section": "functional specs"}


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _found(res):
    return sorted(
        (f.name, sorted(f.fields.items()), sorted(f.about.items())) for f in res.findings
    )


def _exp(name, fields, about=FS):
    return (name, sorted(fields.items()), sorted(about.items()))


# conformance scenario paragraph-before-first-heading of module-structure:old-syntax-rejection
def test_paragraph_before_first_heading(tmp_path):
    res = _read(tmp_path, IMPL + "***functional specs***\n\n:Implementation: has an entry point.\n\n" + ENTRY)
    assert _found(res) == [
        _exp("content-before-first-functionality", {"raw": ":Implementation: has an entry point."})
    ]


# conformance scenario list-before-first-heading of module-structure:old-syntax-rejection
def test_list_before_first_heading(tmp_path):
    res = _read(tmp_path, IMPL + "***functional specs***\n\n- :Implementation: has an entry point.\n-\n\n" + ENTRY)
    assert _found(res) == sorted([
        _exp("content-before-first-functionality", {"raw": ":Implementation: has an entry point."}),
        _exp("list-item-empty-or-starts-with-comment", {}),
    ])


# conformance scenario fence-before-first-heading of module-structure:old-syntax-rejection
def test_fence_before_first_heading(tmp_path):
    res = _read(tmp_path, IMPL + "***functional specs***\n\n```\ncode\n```\n\n" + ENTRY)
    assert _found(res) == [_exp("content-before-first-functionality", {"raw": "code"})]


# conformance scenario empty-functional-specs of module-structure:old-syntax-rejection
def test_empty_functional_specs(tmp_path):
    res = _read(tmp_path, IMPL + "***functional specs***\n")
    assert _found(res) == [_exp("functional-specs-without-functionality", {})]


# conformance scenario setext-heading-before-first-functionality of module-structure:old-syntax-rejection
def test_setext_heading_before_first_functionality(tmp_path):
    res = _read(tmp_path, IMPL + "***functional specs***\n\nentry-point\n===========\n\n" + ENTRY)
    assert _found(res) == [_exp("content-before-first-functionality", {"raw": "entry-point"})]


# conformance scenario line-after-whitespace-control of module-structure:old-syntax-rejection
def test_line_after_whitespace_control(tmp_path):
    text = IMPL + "{% if true -%}\n\n\nStray text.\n{% endif %}\n\n***functional specs***\n"
    res = _read(tmp_path, text)
    got = sorted((f.name, sorted(f.fields.items()), sorted(f.about.items()), f.line) for f in res.findings)
    sec = {"file": "main.plain", "section": "implementation reqs"}
    assert got == sorted([
        ("text-outside-functional-specs", [("raw", "Stray text.")], sorted(sec.items()), 8),
        ("functional-specs-without-functionality", [], sorted(FS.items()), None),
    ], key=lambda x: x[0])
