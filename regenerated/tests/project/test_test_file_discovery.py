# conformance tests of project:test-file-discovery
import os

from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


def tf(sid, text, tail=""):
    return (
        "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n"
        f"# {sid}\n{text}{tail}\n\n***acceptance tests***\n"
    )


def run(tmp_path):
    return read_project(
        str(tmp_path / "main.plain"), [str(tmp_path)], [str(tmp_path / "tests")], False, False
    )


def w(tmp_path, rel, data):
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        p.write_bytes(data)
    else:
        p.write_text(data)


# conformance scenario files-before-subdirectories of project:test-file-discovery
def test_files_before_subdirectories(tmp_path):
    w(tmp_path, "main.plain", WF)
    (tmp_path / "tests").mkdir()
    os.symlink(str(tmp_path / "tests"), str(tmp_path / "tests" / "again"))
    w(tmp_path, "tests/z.plain", tf("in-z", "It runs from z."))
    w(tmp_path, "kept/b.plain", tf("in-b", "It runs from b."))
    os.symlink(str(tmp_path / "kept" / "b.plain"), str(tmp_path / "tests" / "b.plain"))
    w(tmp_path, "tests/a/q.plain", tf("in-a-q", "It runs from a/q."))
    res = run(tmp_path)
    assert res.findings == [], res.findings
    fs = res.modules[0]["tree"]["functional specs"]
    assert [f["id"] for f in fs] == ["entry-point"], fs
    got = [(s["id"], s["text"]) for s in fs[0]["conformance_tests"]]
    assert got == [
        ("in-b", "It runs from b."),
        ("in-z", "It runs from z."),
        ("in-a-q", "It runs from a/q."),
    ], got
    assert fs[0]["acceptance_tests"] == [], fs[0]


# conformance scenario files-merged-in-discovery-order of project:test-file-discovery
def test_files_merged_in_discovery_order(tmp_path):
    w(tmp_path, "main.plain", WF)
    a = tf("first", "It runs first.").replace(
        "***acceptance tests***\n", "***acceptance tests***\n\n# first-fails\nIt fails first.\n"
    )
    w(tmp_path, "tests/a.plain", a)
    w(tmp_path, "tests/b.plain", tf("second", "It runs second."))
    res = run(tmp_path)
    assert res.findings == [], res.findings
    f = res.modules[0]["tree"]["functional specs"][0]
    assert [(s["id"], s["text"]) for s in f["conformance_tests"]] == [
        ("first", "It runs first."),
        ("second", "It runs second."),
    ], f
    assert [(s["id"], s["text"]) for s in f["acceptance_tests"]] == [
        ("first-fails", "It fails first.")
    ], f


# conformance scenario every-faulty-file-reported of project:test-file-discovery
def test_every_faulty_file_reported(tmp_path):
    w(tmp_path, "main.plain", WF)
    w(tmp_path, "tests/a.plain", tf("runs", "It runs.", "A" * 9000))
    b = tf("runs", "It runs.").replace("module: main", "module: other").encode()
    b = b.replace(b"It runs.", b"It runs.\xff")
    w(tmp_path, "tests/b.plain", b)
    res = run(tmp_path)
    got = sorted((f.name, f.fields, f.about) for f in res.findings)
    assert got == [
        ("base64-data-in-plain-file", {"length": 9000}, {"file": "tests/a.plain"}),
        ("file-not-utf8", {}, {"file": "tests/b.plain"}),
    ], got
