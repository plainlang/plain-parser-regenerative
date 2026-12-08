# conformance tests of files:module-lookup
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def _w(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _read(path, dirs):
    return read_project(path, [str(d) for d in dirs], [], False, False)


def _finds(res):
    return [(f.name, f.fields, f.about) for f in res.findings]


def _check_ok(res):
    assert res.findings == [], res.findings
    assert res.modules is not None and len(res.modules) == 1, res.modules
    m = res.modules[0]
    assert m["name"] == "main", m
    assert m["tree"]["functional specs"][0]["id"] == "entry-point", m
    return m["tree"]["functional specs"][0]["markdown"]


# conformance scenario lookup-module-directory-first of files:module-lookup
def test_lookup_module_directory_first(tmp_path):
    _w(tmp_path / "main.plain", WF)
    _w(tmp_path / "templates" / "main.plain",
       WF.rstrip("\n") + " It is read from the template directory.\n")
    res = _read("main.plain", [tmp_path, tmp_path / "templates"])
    assert _check_ok(res) == ":Implementation: has an entry point."


# conformance scenario module-name-without-directories of files:module-lookup
def test_module_name_without_directories(tmp_path):
    _w(tmp_path / "specs" / "main.plain",
       WF.rstrip("\n") + " It is read from specs.\n")
    _w(tmp_path / "templates" / "main.plain", WF)
    res = _read("specs/main.plain", [tmp_path / "templates"])
    assert _check_ok(res) == ":Implementation: has an entry point."


# conformance scenario wrong-suffix of files:module-lookup
def test_wrong_suffix(tmp_path):
    res = _read("main.txt", [tmp_path])
    assert _finds(res) == [
        ("file-extension-not-plain", {"suffix": ".txt"}, {"file": "main.txt"})
    ], res.findings
    assert res.modules is None, res.modules


# conformance scenario no-suffix of files:module-lookup
def test_no_suffix(tmp_path):
    _w(tmp_path / "main.plain", WF)
    res = _read("main", [tmp_path])
    assert _finds(res) == [
        ("file-extension-not-plain", {"suffix": ""}, {"file": "main"})
    ], res.findings


# conformance scenario only-suffix of files:module-lookup
def test_only_suffix(tmp_path):
    _w(tmp_path / ".plain", WF)
    res = _read(".plain", [tmp_path])
    assert _finds(res) == [
        ("file-extension-not-plain", {"suffix": ""}, {"file": ".plain"})
    ], res.findings


# conformance scenario missing-module of files:module-lookup
def test_missing_module(tmp_path):
    res = _read("main.plain", [tmp_path])
    assert _finds(res) == [
        ("module-not-found", {"module": "main"}, {"file": "main.plain"})
    ], res.findings
    assert res.modules is None, res.modules
