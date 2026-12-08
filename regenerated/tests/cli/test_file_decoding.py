# conformance tests of files:file-decoding
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


# conformance scenario invalid-utf8 of files:file-decoding
def test_invalid_utf8(tmp_path):
    data = WF.rstrip("\n").encode() + b" It serves caf" + b"\xe9"
    (tmp_path / "main.plain").write_bytes(data)
    res = read_project("main.plain", [str(tmp_path)], [], False, False)
    got = [(f.name, f.fields, f.about) for f in res.findings]
    assert got == [("file-not-utf8", {}, {"file": "main.plain"})], got
    assert res.modules is None, res.modules
