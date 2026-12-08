# conformance tests of text:file-text
from plain_parser import read_module

WF = (
    "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
    "***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
)


def _read(tmp_path, text):
    return read_module(str(tmp_path / "main.plain"), text, [str(tmp_path)])


def _with_suffix(suffix):
    return WF[:-1] + suffix + "\n"


def _blob_findings(res):
    return [(f.name, f.fields, f.about) for f in res.findings]


# conformance scenario mixed-line-endings of text:file-text
def test_mixed_line_endings(tmp_path):
    lines = [
        ("***implementation reqs***", "\r\n"),
        ("", "\r\n"),
        ("- :Implementation: is built from this module alone.", "\r\n"),
        ("", "\r"),
        ("***functional specs***", "\r"),
        ("", "\r"),
        ("# entry-point", "\n"),
        (":Implementation: has an entry point.", "\n"),
    ]
    text = "".join(a + b for a, b in lines)
    res = _read(tmp_path, text)
    assert res.findings == []
    assert [l.rstrip(" \t") for l in res.text.splitlines()] == WF.splitlines()


# conformance scenario base64-run-below-limit of text:file-text
def test_base64_run_below_limit(tmp_path):
    res = _read(tmp_path, _with_suffix(" " + "A" * 8191))
    assert res.findings == [], res.findings


# conformance scenario base64-blob of text:file-text
def test_base64_blob(tmp_path):
    res = _read(tmp_path, _with_suffix(" " + "A" * 8192))
    assert _blob_findings(res) == [
        ("base64-data-in-plain-file", {"length": 8192}, {"file": "main.plain"})
    ], res.findings


# conformance scenario data-uri-counted of text:file-text
def test_data_uri_counted(tmp_path):
    res = _read(tmp_path, _with_suffix(" data:image/png;base64," + "A" * 8192 + "=="))
    assert _blob_findings(res) == [
        ("base64-data-in-plain-file", {"length": 8216}, {"file": "main.plain"})
    ], res.findings
