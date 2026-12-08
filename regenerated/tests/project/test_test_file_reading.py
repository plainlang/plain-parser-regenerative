# conformance tests of project:test-file-reading
import os

from plain_parser import read_project

WF = """***implementation reqs***

- :Implementation: is built from this module alone.

***functional specs***

# entry-point
:Implementation: has an entry point.
"""

TF = """---
module: main
func_id: entry-point
---

***conformance tests***

# runs
It runs.

***acceptance tests***
"""

T2 = """---
module: main
func_id: entry-point
---

***conformance tests***

# runs-elsewhere
It runs from elsewhere.

***acceptance tests***
"""


# conformance scenario file-named-from-entry-directory of project:test-file-reading
def test_file_named_from_entry_directory(tmp_path):
    proj = tmp_path / "proj"
    (proj / "tests" / "main").mkdir(parents=True)
    (proj / "main.plain").write_text(WF)
    (proj / "tests" / "main" / "entry-point.plain").write_text(TF)
    (proj / "tests" / "main" / "notes.md").write_bytes(b"\xff\xfe")
    (tmp_path / "real-elsewhere").mkdir()
    (tmp_path / "real-elsewhere" / "t2.plain").write_text(T2)
    os.symlink(str(tmp_path / "real-elsewhere"), str(tmp_path / "elsewhere"))
    res = read_project(
        str(proj / "main.plain"),
        [str(proj)],
        [str(proj / "tests"), str(tmp_path / "elsewhere")],
        False,
        False,
    )
    assert res.findings == [], res.findings
    assert [m["name"] for m in res.modules] == ["main"], res.modules
    fs = res.modules[0]["tree"]["functional specs"]
    assert [f["id"] for f in fs] == ["entry-point"], fs
    got = [(s["id"], s["text"]) for s in fs[0]["conformance_tests"]]
    assert got == [("runs", "It runs."), ("runs-elsewhere", "It runs from elsewhere.")], got
    assert res.test_files == [
        {"name": "tests/main/entry-point.plain", "module": "main", "func_id": "entry-point"},
        {"name": "../elsewhere/t2.plain", "module": "main", "func_id": "entry-point"},
    ], res.test_files
    assert res.resources == {}, res.resources
