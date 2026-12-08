# conformance tests of project:project-result
from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""


# conformance scenario whole-result-shape of project:project-result
def test_whole_result_shape(tmp_path):
    (tmp_path / "main.plain").write_text(WF)
    res = read_project(
        str(tmp_path / "main.plain"), [str(tmp_path)], [str(tmp_path / "tests")], False, False
    )
    parts = {k: v for k, v in vars(res).items() if v is not None}
    assert set(parts) == {"modules", "test_files", "resources", "findings"}, parts
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    assert res.test_files == [], res.test_files
    assert res.resources == {}, res.resources
    assert res.findings == [], res.findings


# conformance scenario entry-without-tree of project:project-result
def test_entry_without_tree(tmp_path):
    text = (
        '---\nexported_concepts:\n  - ":Board:"\n---\n'
        "***implementation reqs***\n\n- :Implementation: is built from this module alone.\n\n"
        "Stray paragraph.\n\n***functional specs***\n\n# entry-point\n:Implementation: has an entry point.\n"
    )
    (tmp_path / "main.plain").write_text(text)
    res = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    parts = {k for k, v in vars(res).items() if v is not None}
    assert parts == {"modules", "findings"}, parts
    assert res.modules == [{"name": "main"}], res.modules
    got = [(f.name, f.fields, f.about) for f in res.findings]
    assert got == [
        (
            "text-outside-functional-specs",
            {"raw": "Stray paragraph."},
            {"file": "main.plain", "section": "implementation reqs"},
        )
    ], got
